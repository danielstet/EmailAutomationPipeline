"""Email Router: try the department model (M3), then explore the data (M2).

Run from the repo root:  streamlit run app.py
"""
import re
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

DATA_FILE = Path(__file__).parent / "data" / "emails_clean.csv"
DEPARTMENTS = ["billing", "sales", "support", "hr", "marketing", "unclear"]
NO_LABEL = "(no label)"
SOURCES = {
    "multilang_tickets": "IT support tickets",
    "spam_dataset": "Spam dataset",
    "support_tickets": "Customer support tickets",
}
# Chart colours (validated categorical palette, slots 1 and 2).
BLUE, ORANGE = "#2a78d6", "#eb6834"
SEED = 42  # same split and seed as model.ipynb

st.set_page_config(page_title="Email Router", page_icon="📧", layout="wide")


@st.cache_data
def load() -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE, keep_default_na=False)
    df["department"] = df["department"].replace("", NO_LABEL)
    df["body_length"] = df["body"].str.len()
    df["spam_label"] = df["spam"].map({0: "Not spam", 1: "Spam"})
    return df


@st.cache_resource
def train_router():
    """The M3 choice, exactly as in model.ipynb: Linear SVM on TF-IDF of subject + body,
    trained on the same 80% train split. Scores are measured on the 20% test split."""
    df = pd.read_csv(DATA_FILE, keep_default_na=False)
    lab = df[df["department"] != ""].copy()
    lab["text"] = lab["subject"] + "\n" + lab["body"]
    train, test = train_test_split(lab, test_size=0.2, stratify=lab["department"], random_state=SEED)
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
        LinearSVC(class_weight="balanced", random_state=SEED),
    ).fit(train["text"], train["department"])
    pred = model.predict(test["text"])
    always = train["department"].mode()[0]
    scores = {
        "accuracy": accuracy_score(test["department"], pred),
        "macro_f1": f1_score(test["department"], pred, average="macro", zero_division=0),
        "always": always,
        "base_accuracy": (test["department"] == always).mean(),
        "base_macro_f1": f1_score(test["department"], [always] * len(test), average="macro", zero_division=0),
        "n_test": len(test),
    }
    # One unseen test email per department, drawn with the fixed seed (not picked by hand).
    examples = test.groupby("department").sample(n=1, random_state=SEED)
    return model, scores, examples


def mask(text: str) -> str:
    """Hide email addresses and long numbers, as on the results page."""
    text = re.sub(r"\S+@\S+", "[email]", text)
    return re.sub(r"\d[\d\s-]{5,}\d", "[number]", text)


def route(model, text: str):
    """Predicted department, runner-up, top score, and the words that pushed it there."""
    vec, svm = model.named_steps["tfidfvectorizer"], model.named_steps["linearsvc"]
    x = vec.transform([text])
    scores = svm.decision_function(x)[0]
    order = scores.argsort()[::-1]
    best = order[0]
    words = vec.get_feature_names_out()[x.indices]
    pushes = x.data * svm.coef_[best, x.indices]
    top = [w for w, v in sorted(zip(words, pushes), key=lambda p: -p[1]) if v > 0][:6]
    return svm.classes_[best], svm.classes_[order[1]], scores[best], top


emails = load()
labelled_all = emails[emails["department"] != NO_LABEL]
router, router_scores, router_examples = train_router()

# Baselines are fixed on the full dataset: they're the numbers M3 has to beat.
majority_dept = labelled_all["department"].mode()[0]
dept_baseline = (labelled_all["department"] == majority_dept).mean()
spam_baseline = (emails["spam"] == 0).mean()

# --- Sidebar filters ---------------------------------------------------------
st.sidebar.header("Filters")
sources = st.sidebar.multiselect(
    "Source dataset",
    options=list(SOURCES),
    default=list(SOURCES),
    format_func=SOURCES.get,
)
departments = st.sidebar.multiselect(
    "Department",
    options=DEPARTMENTS + [NO_LABEL],
    default=DEPARTMENTS + [NO_LABEL],
    help="'(no label)' = emails from sources without a reliable department label.",
)
spam_choice = st.sidebar.radio("Spam", ["All", "Spam only", "Not spam only"])

view = emails[emails["source"].isin(sources) & emails["department"].isin(departments)]
if spam_choice == "Spam only":
    view = view[view["spam"] == 1]
elif spam_choice == "Not spam only":
    view = view[view["spam"] == 0]
labelled = view[view["department"] != NO_LABEL]

st.sidebar.caption(f"Showing {len(view):,} of {len(emails):,} emails")

# --- Header + result ----------------------------------------------------------
s = router_scores
st.title("📧 Email Router")
st.markdown(
    "#### Sends every incoming email to the right team, for start-ups that want to stop "
    "sorting the shared inbox by hand."
)
st.success(
    f"**Our model sends {s['accuracy']:.1%} of emails to the right department.** "
    f"Sending everything to {s['always']} gets {s['base_accuracy']:.1%}, but never reaches "
    "billing, sales, hr or unclear. Counting all five departments equally (macro-F1), the "
    f"model scores {s['macro_f1']:.2f} against {s['base_macro_f1']:.2f}."
)
st.caption(
    f"Measured on {s['n_test']:,} test emails the model never saw. Full results: "
    "[results page](https://danielstet.github.io/EmailAutomationPipeline/)."
)

# --- Try it -------------------------------------------------------------------
st.subheader("Try it: where should this email go?")
st.caption(
    "Paste an email, or load a test email the model never saw. Department only for now: "
    "the spam filter and the reply / forward / escalate step come next."
)


def load_example(dept: str) -> None:
    row = router_examples[router_examples["department"] == dept].iloc[0]
    st.session_state.update(
        subject=mask(row["subject"]), body=mask(row["body"]), real_label=dept,
        example_text=mask(row["subject"]) + "\n" + mask(row["body"]), routed=True,
    )


def mark_routed() -> None:
    st.session_state["routed"] = True


example_cols = st.columns(len(router_examples) + 1)
example_cols[0].markdown("**Load an example:**")
for col, dept in zip(example_cols[1:], router_examples["department"]):
    col.button(dept, on_click=load_example, args=(dept,), width="stretch")

st.text_input("Subject", key="subject", placeholder="e.g. Invoice for March is wrong")
st.text_area("Body", key="body", height=140, placeholder="Paste the email text here")
st.button("Route this email", type="primary", on_click=mark_routed)

if st.session_state.get("routed"):
    text = st.session_state.get("subject", "") + "\n" + st.session_state.get("body", "")
    if not text.strip():
        st.warning("Paste a subject or a body first.")
    else:
        dept, runner_up, top_score, why = route(router, text)
        res_left, res_right = st.columns([1, 2])
        res_left.metric("Send to", dept)
        res_left.caption(f"Second choice: {runner_up}")
        with res_right:
            if why:
                st.markdown("**Words that pushed it to " + dept + ":** " + ", ".join(f"`{w}`" for w in why))
            if top_score < 0:
                st.info("No department fits clearly, so this is the closest guess.")
            if st.session_state.get("example_text") == text:
                real = st.session_state["real_label"]
                verdict = "right ✓" if real == dept else "wrong ✗"
                st.markdown(f"**Real label:** {real}. The model was {verdict}")

st.divider()
st.subheader("What's in the inbox")

# --- Metrics ------------------------------------------------------------------
if view.empty:
    st.warning("No emails match these filters.")
    st.stop()

top_share = labelled["department"].value_counts(normalize=True) if not labelled.empty else None
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric(
    "Spam rate",
    f"{view['spam'].mean():.1%}",
    help="KPI the operations manager checks first: how much of the inbox is junk.",
)
m2.metric("Emails", f"{len(view):,}")
m3.metric(
    f"Largest department: {top_share.index[0]}" if top_share is not None else "Largest department",
    f"{top_share.iloc[0]:.1%}" if top_share is not None else "n/a",
    help="Share of the labelled emails in view that go to the biggest department.",
)
m4.metric(
    "Baseline: department",
    f"{dept_baseline:.1%}",
    help=f"Always predict '{majority_dept}' (the most common class), on all "
    f"{len(labelled_all):,} labelled emails. The M3 model must beat this.",
)
m5.metric(
    "Baseline: spam",
    f"{spam_baseline:.1%}",
    help=f"Always predict 'not spam', on all {len(emails):,} emails. "
    "The M3 spam filter must beat this.",
)

# --- Charts -------------------------------------------------------------------
left, right = st.columns(2)

with left:
    st.subheader("Where should the email go?")
    st.caption("Emails per department (labelled emails in the current filter).")
    counts = (
        labelled["department"].value_counts().reindex(DEPARTMENTS, fill_value=0)
        .rename_axis("department").reset_index(name="emails")
    )
    bars = alt.Chart(counts).mark_bar(
        color=BLUE, size=36, cornerRadiusTopLeft=4, cornerRadiusTopRight=4
    ).encode(
        x=alt.X("department:N", sort=DEPARTMENTS, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("emails:Q", title="Emails"),
        tooltip=["department", alt.Tooltip("emails:Q", format=",")],
    )
    labels = bars.mark_text(dy=-8, color="#52514e").encode(text=alt.Text("emails:Q", format=","))
    st.altair_chart((bars + labels).properties(height=320), width="stretch")

with right:
    st.subheader("Is spam different from real mail?")
    st.caption("Distribution of email body length, spam vs. not spam.")
    hist = alt.Chart(view).mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2).encode(
        x=alt.X("body_length:Q", bin=alt.Bin(maxbins=40), title="Body length (characters)"),
        y=alt.Y("count():Q", title="Emails"),
        color=alt.Color(
            "spam_label:N",
            scale=alt.Scale(domain=["Not spam", "Spam"], range=[BLUE, ORANGE]),
            legend=alt.Legend(title=None, orient="top"),
        ),
        row=alt.Row("spam_label:N", title=None, header=alt.Header(labelAngle=0, labelAlign="left")),
        tooltip=["spam_label", alt.Tooltip("count():Q", title="emails", format=",")],
    ).properties(height=120).resolve_scale(y="independent")
    st.altair_chart(hist, width="stretch")

# --- Sample table ---------------------------------------------------------------
st.subheader("Sample of the cleaned data")
st.caption("First 50 emails in the current filter (rows are shuffled). Body cut to 150 characters.")
sample = view.head(50).assign(body=lambda d: d["body"].str.slice(0, 150))
st.dataframe(
    sample[["id", "source", "from", "subject", "body", "spam", "department"]],
    hide_index=True,
    width="stretch",
)
st.caption("Source: data/emails_clean.csv, built by scripts/build_dataset.py from three Kaggle datasets.")
