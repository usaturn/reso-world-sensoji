import sys, re, pathlib
brief = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").split("\n")
outdir = pathlib.Path(sys.argv[2])
i = 0
n_diff = 0
log = []
while i < len(brief):
    line = brief[i]
    if line.startswith("```") and line.strip() != "```":
        lang = line[3:].strip()
        body = []
        j = i + 1
        while brief[j] != "```":
            body.append(brief[j]); j += 1
        # nearest preceding non-empty line
        k = i - 1
        while brief[k].strip() == "":
            k -= 1
        prev = brief[k]
        if lang == "diff":
            n_diff += 1
            p = outdir / f"{n_diff:02d}.diff"
            p.write_text("\n".join(body) + "\n", encoding="utf-8")
            log.append(f"diff {n_diff:02d} line {i+1} lines={len(body)} prev={prev[:60]!r}")
        elif lang == "python":
            m = re.search(r"`([^`]+)`", prev)
            path = m.group(1) if m else None
            log.append(f"python line {i+1} lines={len(body)} path={path} prev={prev[:70]!r}")
            if path and ("を作る。" in prev or "を次の内容に置き換える。" in prev):
                pp = pathlib.Path(path)
                pp.parent.mkdir(parents=True, exist_ok=True)
                pp.write_text("\n".join(body) + "\n", encoding="utf-8")
                log.append(f"  WROTE {path}")
            else:
                log.append("  NOT WRITTEN (no matching verb)")
        i = j + 1
        continue
    i += 1
print("\n".join(log))
