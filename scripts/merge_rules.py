"""Merge contiguous same-policy Stash rule blocks, preserving order."""
import json, re, subprocess, sys
from pathlib import Path
from urllib.request import urlopen
from time import sleep

GROUPS = {
    "Direct-Lan": ["Direct", "Lan"],
    "Apple": ["AppleCN", "AppleServers"],
    "Proxy-First": ["Github", "Microsoft", "YouTube", "Twitter", "Telegram", "Steam", "PrimeVideo", "TikTok"],
    "Proxy-Second": ["Google", "OneDrive", "Epic", "Emby", "Bahamut", "Netflix", "Disney", "HBO"],
}
HEADER = "# Source: Repcz/Tool (X), MIT; see LICENSE\n"
DOMAIN = re.compile(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*")

def parse(source, name):
    lines = [s.strip() for s in source.lstrip("\ufeff").splitlines() if s.strip() and not s.strip().startswith(("#", "//"))]
    if not lines or any(not re.fullmatch(r"[-A-Z0-9]+,.+", s) for s in lines):
        raise ValueError(f"{name}: empty or malformed list")
    expected = re.search(r"^#\s*规则统计:\s*(\d+)\s*$", source, re.M)
    if expected and int(expected.group(1)) != len(lines):
        raise ValueError(f"{name}: upstream count mismatch")
    return lines

def merge(lists):
    raw = [s for group in lists for s in group]
    unique = list(dict.fromkeys(raw))
    assert set(unique) == set(raw) and len(unique) == len(set(unique))
    return raw, unique

def lan_no_resolve(lines):
    """Avoid early DNS lookups for LAN IP ranges, preserving other rules."""
    result = []
    changed = 0
    for line in lines:
        parts = line.split(",")
        if parts[0] in ("IP-CIDR", "IP-CIDR6"):
            if "no-resolve" not in parts[2:]:
                if len(parts) != 2:
                    raise ValueError(f"Unexpected LAN IP options: {line}")
                line += ",no-resolve"
                changed += 1
            if not line.endswith(",no-resolve"):
                raise ValueError(f"Unexpected LAN IP rule layout: {line}")
        result.append(line)
    return result, changed

def split_prefix(lines):
    domains = []
    for line in lines:
        p = line.split(",")
        if len(p) != 2 or p[0] not in ("DOMAIN", "DOMAIN-SUFFIX") or not DOMAIN.fullmatch(p[1]):
            break
        domains.append(("+." if p[0] == "DOMAIN-SUFFIX" else "") + p[1])
    return domains, lines[len(domains):]

def download(commit, name):
    url = f"https://raw.githubusercontent.com/Repcz/Tool/{commit}/Stash/Rules/{name}.list"
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                return response.read().decode("utf-8-sig")
        except Exception:
            if attempt == 2:
                raise
            sleep(2 ** attempt)

def self_test():
    a = ["DOMAIN,a.example", "IP-CIDR,10.0.0.0/8,no-resolve"]
    b = ["DOMAIN,a.example", "DOMAIN-SUFFIX,b.example", "IP-ASN,123"]
    raw, unique = merge([a, b])
    assert unique == a + b[1:] and len(raw) == 5
    assert split_prefix(unique) == (["a.example"], unique[1:])
    assert split_prefix(["DOMAIN-SUFFIX,b.example", "PROCESS-NAME,foo"]) == (["+.b.example"], ["PROCESS-NAME,foo"])
    assert lan_no_resolve(["IP-CIDR,10.0.0.0/8", "IP-CIDR6,::1/128", "IP-CIDR,192.168.0.0/16,no-resolve", "DOMAIN,a.example"]) == (["IP-CIDR,10.0.0.0/8,no-resolve", "IP-CIDR6,::1/128,no-resolve", "IP-CIDR,192.168.0.0/16,no-resolve", "DOMAIN,a.example"], 2)
    assert lan_no_resolve(["IP-CIDR,10.0.0.0/8,no-resolve"])[1] == 0
    assert parse("# test\nDOMAIN,a.example\n", "test") == ["DOMAIN,a.example"]
    try:
        parse("<html>error</html>", "test")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid input accepted")

def main():
    self_test()
    commit, output, mihomo = sys.argv[1:]
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("invalid upstream commit")
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    report = {"source": "Repcz/Tool", "commit": commit, "groups": {}}
    for group, names in GROUPS.items():
        raw, unique = merge([parse(download(commit, n), n) for n in names])
        changed = 0
        if group == "Direct-Lan":
            # Intentional behavior change: only known IPs match LAN CIDRs.
            unique, changed = lan_no_resolve(unique)
            unique = list(dict.fromkeys(unique))
            assert all(s.endswith(",no-resolve") for s in unique if s.startswith(("IP-CIDR,", "IP-CIDR6,")))
        target = out / f"{group}.list"
        target.write_text(HEADER + "\n".join(unique) + "\n", encoding="utf-8")
        assert parse(target.read_text(encoding="utf-8"), group) == unique
        stats = {"sources": names, "input": len(raw), "unique": len(unique), "duplicates": len(raw)-len(unique)}
        if group == "Direct-Lan":
            stats["no_resolve_added"] = changed
        # Optional MRS variants: only the contiguous domain prefix, never
        # reorder special rules or remove IP resolution parameters.
        if group in ("Direct-Lan", "Apple"):
            domains, extra = split_prefix(unique)
            if not domains or not extra:
                raise ValueError(f"{group}: unexpected prefix layout")
            domain_path = out / f"{group}-domain.txt"
            domain_path.write_text("\n".join(domains) + "\n", encoding="utf-8")
            binary = out / f"{group}.mrs"
            subprocess.run([mihomo, "convert-ruleset", "domain", "text", str(domain_path), str(binary)], check=True)
            if not binary.is_file() or not binary.stat().st_size:
                raise ValueError(f"{group}: empty MRS")
            domain_path.unlink()
            (out / f"{group}-extra.list").write_text(HEADER + "\n".join(extra) + "\n", encoding="utf-8")
            assert len(domains) + len(extra) == len(unique)
            stats.update(optional_mrs_domain_input=len(domains), optional_extra=len(extra))
        report["groups"][group] = stats
        print(group, stats)
    (out / "merged-manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
