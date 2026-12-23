"""Prints the story and remembers which checks passed."""
from dataclasses import dataclass

GREEN, RED, BOLD, GREY, END = "\033[32m", "\033[31m", "\033[1m", "\033[90m", "\033[0m"


@dataclass(frozen=True)
class Check:
    stage: str
    claim: str
    passed: bool
    proof: str                       # the automated test or eval that checks the same thing


class Narrator:
    def __init__(self, wait: bool):
        self.wait, self.stage, self.checks = wait, "", []

    def start(self, stage: str, about: str) -> None:
        self.stage = stage
        print(f"\n{BOLD}{'=' * 78}\n{stage}\n{'=' * 78}{END}\n{about}\n")

    def say(self, text: str) -> None:
        print(text, flush=True)

    def chat(self, who: str, text: str) -> None:
        print(f"  {BOLD}{who}:{END} {text}")

    def detail(self, text: str) -> None:
        print(f"  {GREY}{text}{END}", flush=True)

    def check(self, claim: str, passed: bool, proof: str = "") -> None:
        self.checks.append(Check(self.stage, claim, bool(passed), proof))
        print(f"  {GREEN + 'PASS' if passed else RED + 'FAIL'}{END}  {claim}", flush=True)

    def look(self, text: str) -> None:
        print(f"\n  {BOLD}On screen:{END} {text}")

    def pause(self) -> None:
        if self.wait:
            input(f"\n{GREY}Press Enter to go on{END}")

    def summary(self) -> bool:
        passed = sum(check.passed for check in self.checks)
        print(f"\n{BOLD}{'=' * 78}\nWhat this run showed: {passed} of {len(self.checks)} checks passed\n{'=' * 78}{END}")
        stage = ""
        for check in self.checks:
            if check.stage != stage:
                stage = check.stage
                print(f"\n{BOLD}{stage}{END}")
            print(f"  {GREEN + 'PASS' if check.passed else RED + 'FAIL'}{END}  {check.claim}")
            if check.proof:
                print(f"        {GREY}also checked by {check.proof}{END}")
        return passed == len(self.checks)
