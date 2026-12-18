from sensing.bundle import build


def test_standalone(tmp_path):
    (tmp_path / "index.html").write_text(
        '<link rel="stylesheet" href="style.css"><script src="app.js" defer></script><body></body>'
    )
    (tmp_path / "app.js").write_text("const cache = {};")
    (tmp_path / "style.css").write_text("body { color: white }")
    for key in ["breath", "results", "replay"]:
        (tmp_path / f"{key}.json").write_text('{"demo":"</script>"}')
    result = build(tmp_path)
    assert result.count("</script>") == 1 and "body { color: white }" in result
    assert '"replay"' in result and "src=" not in result and "style.css" not in result
