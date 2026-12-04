import re

def final_line(text):
    m = re.findall(r"FINAL:\s*(.+)", text or "", flags=re.I)
    return m[-1].strip() if m else ""

def norm(s):
    s = s.lower().strip().strip(".`*\"' ")
    return re.sub(r"\s*([;=])\s*", r"\1", re.sub(r"\s+", " ", s))

def same(a, b):
    if a == b:
        return True
    try:
        return float(a.replace(",", "")) == float(b.replace(",", ""))
    except ValueError:
        return False

def grade(output, gold):
    pred = final_line(output)
    if not pred:
        return False
    p, g = norm(pred), norm(gold)
    pp, gp = [x.strip() for x in p.split(";")], [x.strip() for x in g.split(";")]
    if len(pp) != len(gp):
        return False
    return all(same(x, y) for x, y in zip(pp, gp))