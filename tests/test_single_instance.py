import ctypes
import sys
import uuid
from ctypes import wintypes

import pytest

from flashpic import single_instance


@pytest.mark.skipif(sys.platform != "win32", reason="Windows named mutex")
def test_single_instance_claim_rejects_second_process(monkeypatch):
    activations = []
    monkeypatch.setattr(single_instance, "MUTEX_NAME", f"Local\\FlashPic.Test.{uuid.uuid4().hex}")
    monkeypatch.setattr(
        single_instance,
        "_activate_existing_window",
        lambda: activations.append(True),
    )
    handle = single_instance.claim_single_instance()
    assert handle not in (False, True)
    try:
        assert single_instance.claim_single_instance() is False
        assert activations == [True]
    finally:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        kernel32.CloseHandle(handle)
