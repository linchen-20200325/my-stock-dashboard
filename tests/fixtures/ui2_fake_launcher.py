"""【測試專用】FAKE 夾具驅動真 `app_ui2.py` 的 streamlit 入口（`streamlit run`／`AppTest.from_file` 的目標）。

⛔ 不是產品入口；產品檔不得引用本檔（`tests/test_no_fake_in_product.py`）。邏輯在 `ui2_fake_harness.installed()`。
"""
import os
import runpy
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, _ROOT)
os.chdir(_ROOT)

from tests.fixtures.ui2_fake_harness import installed  # noqa: E402

with installed():       # 離開時還原（AppTest 在 pytest 行程內跑本檔；不還原會污染後續 Real 測試）
    runpy.run_path(os.path.join(_ROOT, "app_ui2.py"), run_name="__main__")
