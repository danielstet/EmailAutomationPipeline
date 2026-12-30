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
NO_LABEL = "no department label"
SOURCES = {
    "multilang_tickets": "IT support tickets (labelled)",
    "spam_dataset": "Spam collection",
    "support_tickets": "Customer support tickets",
}
# Chart colours (validated categorical palette, slots 1 and 2).
BLUE, ORANGE = "#2a78d6", "#eb6834"
SEED = 42  # same split and seed as model.ipynb

# Example emails we wrote (not from the dataset): button label -> (meant for, subject, body).
# Each one is clear to a person; the model routes the first four right. The last is a
# known miss: it reads money words and says billing, where a person would say sales.
EXAMPLES = {
    "billing": ("billing", "Invoice shows the wrong amount",
                "Our latest invoice shows a higher amount than our plan. "
                "Please check the billing and correct it."),
    "sales": ("sales", "Request for a product demo",
              "We are evaluating tools for our company and would like a demo of your "
              "platform and a quote before we decide to purchase."),
    "hr": ("hr", "Onboarding for two new employees",
           "Two new employees start on Monday. Please prepare their contracts, "
           "accounts and onboarding plan."),
    "support": ("support", "App crashes when uploading files",
                "The application crashes every time I upload a large file. "
                "I reinstalled it but the problem continues."),
    "A hard case": ("sales", "Pricing for 50 users",
                    "Hi, we are a team of 50 and are interested in your project management "
                    "platform. Could you send pricing for the annual plan and any volume discount?"),
}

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
    return model, scores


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
router, router_scores = train_router()
# Departments that actually have emails (marketing has none yet).
DATA_DEPTS = [d for d in DEPARTMENTS if (labelled_all["department"] == d).any()]
MISSING_DEPTS = [d for d in DEPARTMENTS if d not in DATA_DEPTS]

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
    "Paste an email, or load one of our examples. Department only for now: "
    "the spam filter and the reply / forward / escalate step come next."
)


def load_example(name: str) -> None:
    meant, subject, body = EXAMPLES[name]
    # Fill the boxes only; the Route button gives the answer.
    st.session_state.update(
        subject=subject, body=body, meant_for=meant, example_text=subject + "\n" + body,
        routed_text=None,
    )


def current_text() -> str:
    return st.session_state.get("subject", "") + "\n" + st.session_state.get("body", "")


def mark_routed() -> None:
    # Remember exactly what was routed; if the text changes, the old answer disappears.
    st.session_state["routed_text"] = current_text()


example_cols = st.columns(len(EXAMPLES) + 1)
example_cols[0].markdown("**Load an example:**")
for col, name in zip(example_cols[1:], EXAMPLES):
    col.button(name, on_click=load_example, args=(name,), width="stretch")
st.caption(
    "Examples we wrote to show each department, plus one the model gets wrong. "
    f"The model's measured accuracy is the {s['accuracy']:.1%} above."
)

st.text_input("Subject", key="subject", placeholder="e.g. Invoice for March is wrong")
st.text_area("Body", key="body", height=140, placeholder="Paste the email text here")
st.button("Route this email", type="primary", on_click=mark_routed)

text = current_text()
if st.session_state.get("routed_text") == text:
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
                meant = st.session_state["meant_for"]
                article = "an" if meant in ("hr", "unclear") else "a"
                if meant == dept:
                    st.markdown(f"**We wrote this as {article} {meant} email.** The model got it right ✓")
                else:
                    st.markdown(
                        f"**We wrote this as {article} {meant} email.** The model got it wrong ✗: it sees "
                        f"words it learned for {dept}. It learned from helpdesk tickets, not real "
                        "customer mail, which is why the next step is testing on real email."
                    )

st.divider()
st.subheader("What's in the inbox")
st.caption(
    f"All {len(emails):,} emails in our dataset: three public Kaggle datasets, "
    "cleaned. Only the IT support tickets come with a department label."
)

# --- Filters ------------------------------------------------------------------
with st.expander("Filter the emails"):
    f1, f2, f3 = st.columns([2, 2, 1])
    sources = f1.multiselect(
        "Where it came from", options=list(SOURCES), default=list(SOURCES), format_func=SOURCES.get
    )
    departments = f2.multiselect(
        "Department",
        options=DATA_DEPTS + [NO_LABEL],
        default=DATA_DEPTS + [NO_LABEL],
        help="'no department label' = spam and customer-support tickets, which have no reliable label.",
    )
    spam_choice = f3.radio("Spam", ["All", "Spam only", "Not spam"])

view = emails[emails["source"].isin(sources) & emails["department"].isin(departments)]
if spam_choice == "Spam only":
    view = view[view["spam"] == 1]
elif spam_choice == "Not spam":
    view = view[view["spam"] == 0]
labelled = view[view["department"] != NO_LABEL]

# --- Metrics ------------------------------------------------------------------
if view.empty:
    st.warning("No emails match these filters.")
    st.stop()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Emails", f"{len(view):,}", help=f"Out of {len(emails):,} in the dataset.")
m2.metric("Spam", f"{view['spam'].mean():.1%}", help="Share of these emails that are spam.")
m3.metric(
    "With a department label",
    f"{len(labelled):,}",
    help="Only these can teach the model where an email goes.",
)
if labelled.empty:
    m4.metric("Biggest department", "n/a")
else:
    top = labelled["department"].value_counts(normalize=True)
    m4.metric(
        f"Biggest department: {top.index[0]}",
        f"{top.iloc[0]:.1%}",
        help="Share of the labelled emails here. Sending everything there is the score to beat.",
    )

# --- Charts -------------------------------------------------------------------
left, right = st.columns(2)

with left:
    st.subheader("Emails per department")
    counts = (
        labelled["department"].value_counts().reindex(DATA_DEPTS, fill_value=0)
        .rename_axis("department").reset_index(name="emails")
    )
    if labelled.empty:
        st.caption("None of the emails in this filter has a department label.")
    else:
        top = labelled["department"].value_counts(normalize=True)
        st.caption(
            f"**{top.index[0].capitalize()} is {top.iloc[0]:.1%} of the labelled emails**, so the "
            "model has few examples of the small departments."
            + (f" No {', '.join(MISSING_DEPTS)} emails in the data yet." if MISSING_DEPTS else "")
        )
    bars = alt.Chart(counts).mark_bar(
        color=BLUE, size=36, cornerRadiusTopLeft=4, cornerRadiusTopRight=4
    ).encode(
        x=alt.X("department:N", sort=DATA_DEPTS, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("emails:Q", title="Emails"),
        tooltip=["department", alt.Tooltip("emails:Q", format=",")],
    )
    labels = bars.mark_text(dy=-8, color="#52514e").encode(text=alt.Text("emails:Q", format=","))
    st.altair_chart((bars + labels).properties(height=320), width="stretch")

with right:
    st.subheader("Spam vs. real mail: length")
    med = view.groupby("spam")["body_length"].median()
    if {0, 1} <= set(med.index):
        st.caption(
            f"**Spam is shorter:** half of it is under {med[1]:.0f} characters, "
            f"against {med[0]:.0f} for real mail."
        )
    else:
        st.caption("Body length of the emails in this filter.")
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
