"""test_nas_tls_revert_chain.py — T12-g 第一批：nas_server 四個 NAS 直連 fetcher verify=False→True＋SSLError 具名 log＋/proxy 502 固定脫敏文案 的還原鏈新頭節

本批改動之檔被舊鏈（A-6 本體／A-6 續）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 接在 `test_a6_revert_chain.a6_revert_for` 最前（最新頭節：nas_tls → c17 → sink → A-6 本體）：`nas_tls_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ origin/main cac839c8（可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
NAS_TLS_BASE_SHA = {'src/data/proxy/nas_server.py': '1d8114fdd0ee3aa6356959d0fc07f601c710d7279f3a321b264ef6f7a989ec9a'}
NAS_TLS_REVERT_PAIRS = {'src/data/proxy/nas_server.py': (('from typing import Optional\nimport hmac\nimport ipaddress\n',
                                   'from typing import Optional\nimport ipaddress\n'),
                                  ('# `/proxy` 失敗時的對外 502 文案（固定；A-6 補強，移植自 #1237 A-SEC-1110 (b)）。例外／SSRF '
                                   '拒絕原因只進 server log，不回呼叫端。\n'
                                   '_PROXY_502_DETAIL = "中繼失敗"\n'
                                   '\n'
                                   '\n'
                                   '# ── 認證 '
                                   '──────────────────────────────────────────────────────────────────\n'
                                   'def _auth(x_api_key: str = Header(None)):\n'
                                   '    # 只改比對方式為常數時間（hmac.compare_digest；utf-8 bytes 避免非 ASCII 使 str 版丟 '
                                   'TypeError）。\n'
                                   '    # 未設 _API_KEY 的既有行為不變（本批不做 fail-closed 503；屬 #1237）。缺 header／空值／非字串 '
                                   '→ 401。\n'
                                   '    if _API_KEY:\n'
                                   '        if (not isinstance(x_api_key, str) or not x_api_key\n'
                                   '                or not hmac.compare_digest(x_api_key.encode("utf-8"), '
                                   '_API_KEY.encode("utf-8"))):\n'
                                   '            raise HTTPException(status_code=401, detail="Invalid API '
                                   'Key")\n',
                                   '# ── 認證 '
                                   '──────────────────────────────────────────────────────────────────\n'
                                   'def _auth(x_api_key: str = Header(None)):\n'
                                   '    if _API_KEY and x_api_key != _API_KEY:\n'
                                   '        raise HTTPException(status_code=401, detail="Invalid API '
                                   'Key")\n'),
                                  ('                    headers=_HDR, timeout=10, verify=True)\n',
                                   '                    headers=_HDR, timeout=10, verify=False)\n'),
                                  ('                }\n'
                                   '            except requests.exceptions.SSLError as e:\n'
                                   '                print(f"[NAS/institutional/{ds}] SSL 憑證驗證失敗（不降級為 '
                                   'verify=False）: {scrub_secrets(str(e))}")\n'
                                   '            except Exception as e:\n',
                                   '                }\n            except Exception as e:\n'),
                                  ('                timeout=10, verify=True)\n',
                                   '                timeout=10, verify=False)\n'),
                                  ('                        return result\n'
                                   '        except requests.exceptions.SSLError as e:\n'
                                   '            print(f"[NAS/margin_balance/{ds}] SSL 憑證驗證失敗（不降級為 '
                                   'verify=False）: {scrub_secrets(str(e))}")\n'
                                   '        except Exception as e:\n',
                                   '                        return result\n        except Exception as e:\n'),
                                  ('                url, headers={"User-Agent": _HDR["User-Agent"]},\n'
                                   '                timeout=15, verify=True)\n'
                                   '            if r.status_code == 200 and r.text.strip():\n',
                                   '                url, headers={"User-Agent": _HDR["User-Agent"]},\n'
                                   '                timeout=15, verify=False)\n'
                                   '            if r.status_code == 200 and r.text.strip():\n'),
                                  ('                            continue\n'
                                   '        except requests.exceptions.SSLError as e:\n'
                                   '            print(f"[NAS/export_yoy] SSL 憑證驗證失敗（不降級為 verify=False）: '
                                   '{scrub_secrets(str(e))}")\n'
                                   '        except Exception as e:\n',
                                   '                            continue\n        except Exception as e:\n'),
                                  ('                headers={"User-Agent": _HDR["User-Agent"], "Accept": '
                                   '"application/json"},\n'
                                   '                timeout=15, verify=True)\n'
                                   '            if r.status_code == 200:\n',
                                   '                headers={"User-Agent": _HDR["User-Agent"], "Accept": '
                                   '"application/json"},\n'
                                   '                timeout=15, verify=False)\n'
                                   '            if r.status_code == 200:\n'),
                                  ('                              '
                                   'f\'dict:signal={result["signal"]}:score={result["score"]}\')\n'
                                   '                    return result\n'
                                   '        except requests.exceptions.SSLError as e:\n'
                                   '            print(f"[NAS/business_indicator] SSL 憑證驗證失敗（不降級為 '
                                   'verify=False）: {scrub_secrets(str(e))}")\n'
                                   '        except Exception as e:\n'
                                   '            print(f"[NAS/business_indicator] {url}: '
                                   '{scrub_secrets(str(e))}")\n',
                                   '                              '
                                   'f\'dict:signal={result["signal"]}:score={result["score"]}\')\n'
                                   '                    return result\n'
                                   '        except Exception as e:\n'
                                   '            print(f"[NAS/business_indicator] {url}: '
                                   '{scrub_secrets(str(e))}")\n'),
                                  ('        raise HTTPException(status_code=502, detail=_PROXY_502_DETAIL)   '
                                   '# 對外固定文案（不含例外原文／URL／內網 IP）；診斷只留上一行 server log（已 scrub）\n',
                                   "        raise HTTPException(status_code=502, detail=f'中繼失敗: "
                                   "{scrub_secrets(str(_e_px))}')\n"))}


def nas_tls_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = NAS_TLS_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} NAS_TLS 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_nas_tls_revert_is_exact_base_source():
    assert set(NAS_TLS_REVERT_PAIRS) == set(NAS_TLS_BASE_SHA)
    for rel in sorted(NAS_TLS_REVERT_PAIRS):
        code = nas_tls_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == NAS_TLS_BASE_SHA[rel], rel
        assert nas_tls_revert_for(rel, code) == code, rel


def test_nas_tls_anchors_present_once_and_never_in_base():
    for rel, pairs in NAS_TLS_REVERT_PAIRS.items():
        cur = (REPO / rel).read_text(encoding="utf-8")
        base = nas_tls_revert_for(rel, cur)
        for new, old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_nas_tls_revert_ignores_other_files():
    assert nas_tls_revert_for("src/services/other.py", "x") == "x"


def test_a6_entry_applies_nas_tls_node_first():
    """結構斷言（不逐字釘整行）：本節在 a6_revert_for 內存在，且巢狀在 sink 節與 A-6 本體之內（先於它們套用）。"""
    import inspect

    from tests.test_a6_revert_chain import a6_revert_for
    a = inspect.getsource(a6_revert_for)
    assert "nas_tls_revert_for(" in a
    # 巢狀呼叫＝內層先套：本節文字位置須在 sink 節與 A-6 本體呼叫之後（即被它們包住、先於它們套用）
    assert a.index("_a6_core_revert_for(file_path") < a.index("a6_sink_revert_for(file_path") < a.index("nas_tls_revert_for(")
