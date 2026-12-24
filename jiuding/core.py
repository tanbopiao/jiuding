"""九鼎 —— 确权主权算子 v1

道统出处：《左传·宣公三年》「昔夏之方有德也，远方图物，贡金九牧，铸鼎象物，
百物而为之备，使民知神奸」。鼎在权在，迁鼎即易主；问鼎轻重，即问权柄归属。

工程映射：体系确权层。九鼎对应九域，域内资产的确权、转移、验链全程
哈希环环相扣：任何一环被篡改，验链即断。权属只增不覆盖，转移即新环。

铭文：铸鼎象物，百物而为之备。
"""

from __future__ import annotations

import copy
import hashlib
import json
import time
from typing import Any, Dict, List, Optional

NINE_DINGS = ("冀", "兖", "青", "徐", "扬", "荆", "豫", "梁", "雍")
"""九鼎名目：九域确权的唯一合法鼎位，出自《尚书·禹贡》九州次第。"""


class JiudingError(Exception):
    """九鼎算子业务异常。"""


def _canonical(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class Jiuding:
    """九域确权登记与验链器。

    - 每鼎独立记账，环环哈希：claim.hash = sha256(prev_hash + 本环内容)。
    - 转移权属不删旧环，另铸新环指向旧环（只增不覆盖）。
    - verify_chain 重算全链，任何篡改立即现形。
    """

    def __init__(self, clock: Optional[Any] = None) -> None:
        self._clock = clock or (lambda: time.time())
        self.dings: Dict[str, List[Dict[str, Any]]] = {d: [] for d in NINE_DINGS}
        self.events: List[Dict[str, Any]] = []

    def _log(self, kind: str, detail: Dict[str, Any]) -> None:
        self.events.append({"ts": self._clock(), "kind": kind, "detail": detail})

    def _seal(self, ding: str, owner: str, asset: str, evidence_hash: str,
              prev_hash: str) -> Dict[str, Any]:
        seq = len(self.dings[ding]) + 1
        body = {"seq": seq, "ding": ding, "owner": owner, "asset": asset,
                "evidence_hash": evidence_hash, "prev_hash": prev_hash}
        digest = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
        return dict(body, hash=digest, ts=self._clock())

    def register_claim(self, ding: str, owner: str, asset: str,
                       evidence_hash: str) -> Dict[str, Any]:
        """在指定鼎位登记权属，返回新环。鼎位非法或资产已有现行权属即拒绝。"""
        if ding not in NINE_DINGS:
            raise JiudingError(f"鼎位非法：{ding!r} 不在九州之内")
        if not owner.strip() or not asset.strip():
            raise JiudingError("权属人与资产名不可为空")
        if self.get_owner(ding, asset) is not None:
            raise JiudingError(f"{ding}鼎之{asset!r}已有现行权属，须走转移不得重铸")
        chain = self.dings[ding]
        prev = chain[-1]["hash"] if chain else "GENESIS"
        claim = self._seal(ding, owner.strip(), asset.strip(), evidence_hash, prev)
        chain.append(claim)
        self._log("claim_registered", {"ding": ding, "asset": asset, "owner": owner})
        return copy.deepcopy(claim)

    def transfer_claim(self, ding: str, asset: str, new_owner: str,
                       evidence_hash: str) -> Dict[str, Any]:
        """转移权属：旧环保留，新环指向旧环（迁鼎即易主）。"""
        current = self.get_owner(ding, asset)
        if current is None:
            raise JiudingError(f"{ding}鼎之{asset!r}无现行权属可移")
        chain = self.dings[ding]
        claim = self._seal(ding, new_owner.strip(), asset.strip(), evidence_hash,
                           chain[-1]["hash"])
        chain.append(claim)
        self._log("claim_transferred",
                  {"ding": ding, "asset": asset, "from": current, "to": new_owner})
        return copy.deepcopy(claim)

    def get_owner(self, ding: str, asset: str) -> Optional[str]:
        """查询某鼎某资产的现行权属人（以链上最新一环为准）；无记录返回 None。"""
        owner: Optional[str] = None
        for claim in self.dings.get(ding, []):
            if claim["asset"] == asset:
                owner = claim["owner"]
        return owner

    def verify_chain(self, ding: str) -> Dict[str, Any]:
        """重算指定鼎位全链哈希，返回验链结论。"""
        if ding not in NINE_DINGS:
            raise JiudingError(f"鼎位非法：{ding!r}")
        prev = "GENESIS"
        for claim in self.dings[ding]:
            body = {k: claim[k] for k in ("seq", "ding", "owner", "asset",
                                          "evidence_hash", "prev_hash")}
            expect = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
            if claim["prev_hash"] != prev or claim["hash"] != expect:
                return {"ding": ding, "ok": False, "broken_at": claim["seq"]}
            prev = claim["hash"]
        self._log("chain_verified", {"ding": ding, "links": len(self.dings[ding])})
        return {"ding": ding, "ok": True, "broken_at": None}

    def ledger(self, ding: str) -> List[Dict[str, Any]]:
        """导出指定鼎位完整权属链（只读深拷贝）。"""
        return copy.deepcopy(self.dings[ding])
