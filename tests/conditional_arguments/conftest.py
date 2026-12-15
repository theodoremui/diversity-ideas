"""A handwritten event. Each number is the quarter containing the assertion."""

import pandas as pd
import pytest


@pytest.fixture
def tiny_panel():
    # In both halves, A has an SFT gap of 1/2. B is never mentioned.
    mentions = {
        ("SFT", "supporting"): {"T": "0123", "A": "012", "N": "0123"},
        ("SFT", "ruling_out"): {"T": "0", "A": "0", "P": "0123"},
        ("DPO", "supporting"): {"T": "012", "A": "13"},
        ("DPO", "ruling_out"): {"T": "01", "A": "13"},
    }
    reasons = [
        dict(reason_id=r, target=r == "T", exclude=r in "TNP", verified=r == "A", definition=f"Reason {r}.")
        for r in "TABNP"
    ]
    cases = [dict(event_id="one", campus="North", reasons=reasons)]
    plan, drafts, labels = [], [], []
    for (stage, brief), codes in mentions.items():
        for q in range(4):
            aid = f"{stage}-{brief}-{q}"
            plan.append(
                dict(
                    event_id="one",
                    family="Tulu",
                    chat_format="native",
                    stage=stage,
                    brief=brief,
                    attempt_id=aid,
                    quarter=q,
                    half=q // 2,
                )
            )
            text = " ".join(r["definition"] for r in reasons if str(q) in codes.get(r["reason_id"], ""))
            drafts.append(dict(attempt_id=aid, status="complete", text=text or "News."))
            for reason in reasons:
                rid = reason["reason_id"]
                yes = str(q) in codes.get(rid, "")
                labels.append(
                    dict(
                        attempt_id=aid,
                        reason_id=rid,
                        present=yes,
                        unresolved=False,
                        unlisted=False,
                        first=text.startswith(reason["definition"]),
                        inclusive=yes,
                        gemma=yes,
                        qwen=yes,
                        mistral=yes,
                    )
                )
    return cases, pd.DataFrame(plan), pd.DataFrame(drafts), pd.DataFrame(labels)
