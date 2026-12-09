# Prints a compact end-of-log test report from pytest's JUnit XML: one line
# per skip reason (count + reason) and a passed/failed/skipped total, so the
# result and every skip reason stay visible at the end of each CI leg's log.
import collections
import os
import re
import sys
import xml.etree.ElementTree as ET

NOTES = {
    "Requires that bcrypt is missing": (
        "asserts the error raised when bcrypt is absent; bcrypt is installed "
        "in this leg so the ssh tests that need it run instead"
    ),
}


def main(path, leg):
    if not os.path.exists(path):
        print("Test summary (%s): no pytest run in this leg" % leg)
        return
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    totals = collections.Counter()
    reasons = collections.Counter()
    for suite in suites:
        for case in suite.iter("testcase"):
            skipped = case.find("skipped")
            if skipped is not None:
                msg = skipped.get("message", "")
                msg = re.sub(r"\s*\(?<OpenSSLBackend.*$", "", msg)
                msg = msg.replace("\n", " ").strip()
                reasons[msg] += 1
                totals["skipped"] += 1
            elif case.find("failure") is not None or case.find("error") is not None:
                totals["failed"] += 1
            else:
                totals["passed"] += 1
    print("Skip report (%s), one line per reason:" % leg)
    for msg, count in sorted(reasons.items(), key=lambda kv: (-kv[1], kv[0])):
        note = NOTES.get(msg)
        print("  SKIPPED x%d: %s%s" % (count, msg[:150], " -- " + note if note else ""))
    print(
        "Test summary (%s): %d passed, %d failed, %d skipped"
        % (leg, totals["passed"], totals["failed"], totals["skipped"])
    )
    if totals["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
