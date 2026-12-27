def claims(mean=84, chart=90, extra=False):
    values = {
        "n_test": 200,
        "disjoint": True,
        "seeds": [11, 22, 33],
        "evaluation": "macro_f1_unweighted",
        "mean_f1": mean,
        "runs": 3,
        "baseline": 80,
        "proposed": chart,
    }
    if extra:
        values["external"] = 76
    return [
        {
            "field": k,
            "value": v,
            "page": 1,
            "region": (
                "Figure 1"
                if k in ("baseline", "proposed")
                else "Table 1"
                if k in ("mean_f1", "runs")
                else "Methods"
            ),
        }
        for k, v in values.items()
    ]


def cases():
    return [
        ("clean_control", "PASS", claims()),
        ("table_arithmetic_bug", "DISCREPANCY", claims(mean=87)),
        ("split_leakage_bug", "DISCREPANCY", claims()),
        ("figure_mismatch_bug", "DISCREPANCY", claims(chart=95)),
        ("insufficient_evidence_abstain", "ABSTAIN", claims(extra=True)),
    ]
