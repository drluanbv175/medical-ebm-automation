"""Cầu nối `tools/so_mu.py` cho gói `app`: số mũ, số chú thích giữ đúng dạng khi rút chữ của bài («10⁹/L»).

`app/` là gói Python còn `tools/` thì không, nên mô-đun được nạp theo đường dẫn tương đối của repo
(cùng cách `cua_ra_docx.py`)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

if "so_mu" not in sys.modules:
    _sp = importlib.util.spec_from_file_location("so_mu", Path(__file__).resolve().parents[2] / "tools" / "so_mu.py")
    _m = importlib.util.module_from_spec(_sp)
    sys.modules["so_mu"] = _m
    _sp.loader.exec_module(_m)

from so_mu import chu_trang, chu_xml, chuan_ky_hieu, doi_sup_html, nfkc_giu_mu, ve_thuong  # noqa: E402,F401
