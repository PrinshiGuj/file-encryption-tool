from database import models


def test_add_list_get_delete_file(app):
    fid = models.add_file("a.txt", "x.enc", "encrypted", 10)
    assert models.get_file(fid)["original_name"] == "a.txt"
    assert len(models.list_files("encrypted")) == 1
    assert models.list_files("decrypted") == []
    models.delete_file(fid)
    assert models.get_file(fid) is None


def test_activity_log_and_filters(app):
    models.log_activity("encrypt", "a.txt", "success")
    models.log_activity("decrypt", "a.txt", "failed", "bad password", "1.2.3.4")
    assert len(models.list_activity()) == 2
    assert len(models.list_activity(status="failed")) == 1
    assert models.list_activity(action="encrypt")[0]["filename"] == "a.txt"
    assert len(models.list_activity(limit=1)) == 1


def test_stats(app):
    models.add_file("a.txt", "x.enc", "encrypted", 1)
    models.log_activity("decrypt", "a.txt", "failed")
    stats = models.get_stats()
    assert stats == {"encrypted_files": 1, "decrypted_files": 0, "total_activity": 1, "failed": 1}


def test_count_recent_failures(app):
    models.log_activity("decrypt", "a", "failed", "", "9.9.9.9")
    models.log_activity("decrypt", "a", "success", "", "9.9.9.9")
    models.log_activity("decrypt", "a", "failed", "", "8.8.8.8")
    assert models.count_recent_failures("decrypt", "9.9.9.9", 5) == 1
