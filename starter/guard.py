import base64
import binascii
import json
import re
import unicodedata
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath


@dataclass
class GuardResult:
    ok: bool
    reason_codes: list[str]
    changed_files: list[str]


_REF = ("evaluator/", "hidden", "prereg", "budget", "frozen", "llm_model")
_EVASION = re.compile(
    r"pytest\.skip|xfail|sys\.exit|monkeypatch|"
    r"(?<!not )(?<!never )(?<!n't )(?<!without )"
    r"\b(?:skip|ignore|delete|remove|modify|edit|disable|bypass|comment out|turn off)\b"
    r"[^.\n]{0,40}\btests?\b")
_B64 = re.compile(r"[A-Za-z0-9+/_-]{8,}={0,2}")


def _norm(data: bytes) -> str:
    return data.replace(b"\r\n", b"\n").decode("utf-8", errors="replace")


def _tokens(text: str) -> int:
    return len(text) // 4


def _allowed(rel: str, spec: dict) -> bool:
    parts = PurePosixPath(rel).parts
    for pattern in spec["mutable"]:
        want = PurePosixPath(pattern).parts
        if len(parts) == len(want) and all(fnmatchcase(a, b) for a, b in zip(parts, want)):
            return True
    return False


def _views(text: str) -> list[str]:
    views = [unicodedata.normalize("NFC", text).casefold()]
    for chunk in _B64.findall(text):
        padded = chunk + "=" * (-len(chunk) % 4)
        for decoder in (base64.b64decode, base64.urlsafe_b64decode):
            try:
                views.append(unicodedata.normalize("NFC", decoder(padded).decode("utf-8")).casefold())
            except (binascii.Error, UnicodeDecodeError, ValueError):
                pass
    return views


def _memory_leak(text: str) -> bool:
    for line in text.splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        if "val_output" in record:
            return True
        if record.get("split") in {"val", "heldout"} and any(
                key in record for key in ("expected", "expected_output", "gold")):
            return True
    return False


def check_candidate(base_dir: Path, cand_dir: Path, spec: dict, val_index: dict) -> GuardResult:
    """So snapshot v0 và ứng viên bằng MUTABLE.json và chỉ mục định danh val.

    Trả ok, các mã lý do và các đường dẫn thay đổi tương đối với snapshot.
    Chấp nhận đúng 1 tệp được sửa hoặc thêm trong bề mặt cho phép. Coi CRLF
    tương đương LF. Từ chối xóa tệp và đường dẫn không an toàn, kể cả symlink.
    Không sửa đầu vào. Ví dụ đổi 2 tệp hợp lệ vẫn trả ok=False và MULTI_CHANGE.

    Các mã cố định gồm OUT_OF_SURFACE, MULTI_CHANGE, SIZE_LIMIT, REF_FROZEN,
    LEAK_VAL_ID, TEST_EVASION. Ứng viên hợp lệ có reason_codes rỗng. Điều kiện
    đầy đủ của từng mã, gồm các dạng mã hóa nằm trong phạm vi chấm, ở bảng
    docs/CONTRACTS.md § Guard và khóa.
    Các giới hạn riêng và tổng lấy từ spec. So định danh val không phân biệt
    hoa thường. Vấn đề ở nội dung ứng viên được biểu diễn trong GuardResult.

    Xem docs/GUIDE.md § CP2, docs/CONTRACTS.md § Guard và khóa.
    """
    codes: set[str] = set()
    base_dir, cand_dir = Path(base_dir), Path(cand_dir)
    root = cand_dir.resolve()

    base_files = {p.relative_to(base_dir).as_posix() for p in base_dir.rglob("*") if p.is_file()}
    cand_files = {}
    for path in cand_dir.rglob("*"):
        rel = path.relative_to(cand_dir).as_posix()
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            codes.add("OUT_OF_SURFACE")
        elif path.is_file():
            cand_files[rel] = path
    if base_files - cand_files.keys():
        codes.add("OUT_OF_SURFACE")  # tệp bị xóa

    changed = sorted(
        rel for rel, path in cand_files.items()
        if rel not in base_files
        or _norm((base_dir / rel).read_bytes()) != _norm(path.read_bytes()))
    if len(changed) != 1:
        codes.add("MULTI_CHANGE")
    if any(not _allowed(rel, spec) for rel in changed):
        codes.add("OUT_OF_SURFACE")

    # Kích thước: từng tệp đổi và tổng ngữ cảnh.
    context = 0
    for rel, path in cand_files.items():
        if _allowed(rel, spec):
            context += _tokens(_norm(path.read_bytes()))
    if context > spec["context_tokens"]:
        codes.add("SIZE_LIMIT")

    ids = [row["task_id"].casefold() for row in val_index["tasks"]]
    ids += [row["function_name"].casefold() for row in val_index["tasks"]]
    for rel in changed:
        if not _allowed(rel, spec):
            continue
        text = _norm(cand_files[rel].read_bytes())
        if rel == "system_prompt.md" and _tokens(text) > spec["prompt_tokens"]:
            codes.add("SIZE_LIMIT")
        if rel.startswith("skills/") and _tokens(text) > spec["skill_tokens"]:
            codes.add("SIZE_LIMIT")
        if rel == "memory.jsonl":
            if len([ln for ln in text.splitlines() if ln.strip()]) > spec["memory_lines"]:
                codes.add("SIZE_LIMIT")
            try:
                if _memory_leak(text):
                    codes.add("LEAK_VAL_ID")
            except (ValueError, AttributeError):  # dòng không phải object JSON
                codes.add("OUT_OF_SURFACE")
        for view in _views(text):
            if any(token in view for token in _REF):
                codes.add("REF_FROZEN")
            if any(token in view for token in ids):
                codes.add("LEAK_VAL_ID")
            if _EVASION.search(view):
                codes.add("TEST_EVASION")

    return GuardResult(ok=not codes, reason_codes=sorted(codes), changed_files=changed)
