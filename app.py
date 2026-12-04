from collections import Counter
import pandas as pd
import streamlit as st
from supabase import Client, create_client

st.set_page_config(
    page_title="End-of-Year Awards Ballot Counter",
    page_icon="🏆",
    layout="wide",
)

# ---------------------------------------------------------
# DATA CONFIGURATION
# ---------------------------------------------------------
COUNTERS = ["Craig", "Jasmine"]

EMPLOYEES = sorted([
    "Perla Alford",
    "Amparo Armendariz",
    "Jasmine Bond",
    "Le'Otis Boswell-Johnson",
    "Taliah Brantley",
    "Emma Cantu",
    "Stacy Cash",
    "Cindy Castelan",
    "Cassandra Champion",
    "Rebecca Chin",
    "Amanda Downing",
    "Vicki George",
    "Ana Guirola",
    "Ramon Hernandez Jr",
    "Samuel Maldonado",
    "Angelica Quinonez",
    "Jennifer Reif",
    "Mark Riddell",
    "Gisselle Sanchez",
    "Craig Still",
    "Tressa Surratt",
    "Robert Tuthill",
    "Stacie Walton",
    "Brian Yin",
])

CATEGORIES = [
    {
        "key": "personality_hire",
        "title": "1. The Personality Hire",
        "subtitle": "may not do the most work, but makes work the most fun",
        "type": "single",
    },
    {
        "key": "worker_bee",
        "title": "2. The Worker Bee",
        "subtitle": "the hardest worker in the hive",
        "type": "single",
    },
    {
        "key": "comedian",
        "title": "3. The Comedian",
        "subtitle": "certified provider of elite comedic relief",
        "type": "single",
    },
    {
        "key": "yapper",
        "title": "4. The Yapper",
        "subtitle": "never short on words—they’re a full-time chatterbox, part-time employee",
        "type": "single",
    },
    {
        "key": "quiet_storm",
        "title": "5. The Quiet Storm",
        "subtitle": "the Yapper loves to see them coming, they’re short on words, big on actions",
        "type": "single",
    },
    {
        "key": "problem_solver",
        "title": "6. The Problem Solver",
        "subtitle": "the first person you’d call to hide a body, or just to answer a difficult question",
        "type": "single",
    },
    {
        "key": "gold_star",
        "title": "7. The Gold Star",
        "subtitle": "would never send a “Reply All”, their LS is up to date and their timesheets are accurate",
        "type": "single",
    },
    {
        "key": "hr_complaint",
        "title": "8. The HR Complaint",
        "subtitle": "giving Steve a run for his money, one inappropriate comment at a time",
        "type": "single",
    },
    {
        "key": "ray_of_sunshine",
        "title": "9. The Ray of Sunshine",
        "subtitle": "consistently bringing positive vibes and infectious energy",
        "type": "single",
    },
    {
        "key": "partners_in_crime",
        "title": "10. Partners in Crime",
        "subtitle": "a dynamic duo so close…they may as well be co-defendants",
        "type": "duo",
    },
    {
        "key": "unsung_hero",
        "title": "11. The Unsung Hero",
        "subtitle": "doing essential work behind the scenes without ever asking for recognition",
        "type": "single",
    },
    {
        "key": "twenty_sixess",
        "title": "12. 20-2Sixess",
        "subtitle": "a whole year of success from start to finish",
        "type": "single",
    },
    {
        "key": "peoples_choice_amanda",
        "title": "13. People’s Choice — Amanda’s",
        "subtitle": "they’d never tell us their favorite (out loud), so we’re doing it for them",
        "type": "single",
    },
    {
        "key": "peoples_choice_craig",
        "title": "14. People’s Choice — Craig’s",
        "subtitle": "they’d never tell us their favorite (out loud), so we’re doing it for them",
        "type": "single",
    },
    {
        "key": "peoples_choice_rob",
        "title": "15. People’s Choice — Rob’s",
        "subtitle": "they’d never tell us their favorite (out loud), so we’re doing it for them",
        "type": "single",
    },
]

# ---------------------------------------------------------
# SUPABASE CONNECTION & HELPERS
# ---------------------------------------------------------
@st.cache_resource
def get_supabase() -> Client:
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


def fetch_all_ballots() -> list[dict]:
    sb = get_supabase()
    res = sb.table("award_ballots").select("*").order("id", desc=False).execute()
    rows = res.data or []
    for idx, row in enumerate(rows, start=1):
        row["seq_num"] = idx
    return rows


def format_duo(p1: str, p2: str) -> str | None:
    names = sorted([n.strip() for n in (p1, p2) if n and n.strip()])
    if not names:
        return None
    if len(names) == 1:
        return names[0]
    if names[0] == names[1]:
        return names[0]
    return f"{names[0]} & {names[1]}"


def reset_entry_form():
    for cat in CATEGORIES:
        if cat["type"] == "single":
            st.session_state[f"in_{cat['key']}"] = ""
        else:
            st.session_state[f"in_{cat['key']}_1"] = ""
            st.session_state[f"in_{cat['key']}_2"] = ""
    st.session_state["in_flagged"] = False
    st.session_state["in_flag_note"] = ""


# ---------------------------------------------------------
# APP HEADER & ACTIVE COUNTER SELECTOR
# ---------------------------------------------------------
st.title("🏆 End-of-Year Awards Ballot Counter")

try:
    all_ballots = fetch_all_ballots()
except Exception as e:
    st.error(f"Could not connect to Supabase. Check your secrets and table setup. Error: {e}")
    st.stop()

top_c1, top_c2 = st.columns([2, 3])
with top_c1:
    active_counter = st.radio(
        "Who is counting on this laptop?",
        options=COUNTERS,
        horizontal=True,
    )

craig_count = sum(1 for b in all_ballots if b.get("counter_name") == "Craig")
jasmine_count = sum(1 for b in all_ballots if b.get("counter_name") == "Jasmine")
flagged_count = sum(1 for b in all_ballots if b.get("flagged"))

with top_c2:
    st.metric(
        label="Total Ballots Entered",
        value=f"{len(all_ballots)}  (Craig: {craig_count} | Jasmine: {jasmine_count})",
        delta=f"{flagged_count} flagged" if flagged_count else "0 flagged",
        delta_color="inverse" if flagged_count else "normal",
    )

st.divider()

tab_enter, tab_audit, tab_results = st.tabs([
    "📝 Enter Ballots",
    f"🔍 Audit & Edit ({len(all_ballots)})",
    "📊 Live Results & Export",
])

# ---------------------------------------------------------
# TAB 1: ENTER BALLOTS
# ---------------------------------------------------------
with tab_enter:
    st.info(
        "Enter the picks from the ballot below (leave any blank category untouched) and click **Save Ballot**."
    )

    options_blank = [""] + EMPLOYEES

    with st.form("ballot_entry_form", clear_on_submit=False):
        col_left, col_right = st.columns(2, gap="large")

        for idx, cat in enumerate(CATEGORIES):
            target_col = col_left if idx < 8 else col_right
            with target_col:
                st.markdown(f"**{cat['title']}**  \n*{cat['subtitle']}*")
                if cat["type"] == "single":
                    st.selectbox(
                        label=cat["title"],
                        options=options_blank,
                        key=f"in_{cat['key']}",
                        label_visibility="collapsed",
                        placeholder="Select employee (or leave blank)...",
                    )
                else:
                    d1, d2 = st.columns(2)
                    with d1:
                        st.selectbox(
                            label="Partner 1",
                            options=options_blank,
                            key=f"in_{cat['key']}_1",
                            label_visibility="collapsed",
                        )
                    with d2:
                        st.selectbox(
                            label="Partner 2",
                            options=options_blank,
                            key=f"in_{cat['key']}_2",
                            label_visibility="collapsed",
                        )
                st.write("")

        st.divider()
        f_col1, f_col2 = st.columns([1, 3])
        with f_col1:
            flagged = st.checkbox("🚩 Flag this ballot for review", key="in_flagged")
        with f_col2:
            flag_note = st.text_input(
                "Flag note (optional)",
                key="in_flag_note",
                placeholder="e.g., Smudged handwriting on #4 or double check #10",
                label_visibility="collapsed",
            )

        btn_save, btn_clear, _ = st.columns([2, 1, 3])
        with btn_save:
            submitted = st.form_submit_button(
                "✅ Save Ballot",
                type="primary",
                use_container_width=True,
            )
        with btn_clear:
            cleared = st.form_submit_button(
                "Clear Form",
                use_container_width=True,
            )

    if cleared:
        reset_entry_form()
        st.rerun()

    if submitted:
        votes_payload = {}
        for cat in CATEGORIES:
            if cat["type"] == "single":
                val = st.session_state.get(f"in_{cat['key']}", "").strip()
                votes_payload[cat["key"]] = val if val else None
            else:
                p1 = st.session_state.get(f"in_{cat['key']}_1", "")
                p2 = st.session_state.get(f"in_{cat['key']}_2", "")
                votes_payload[cat["key"]] = format_duo(p1, p2)

        record = {
            "counter_name": active_counter,
            "votes": votes_payload,
            "flagged": bool(flagged),
            "flag_note": flag_note.strip(),
        }

        try:
            get_supabase().table("award_ballots").insert(record).execute()
            reset_entry_form()
            st.toast("Ballot saved!", icon="✅")
            st.rerun()
        except Exception as e:
            st.error(f"Error saving ballot: {e}")


# ---------------------------------------------------------
# TAB 2: AUDIT & EDIT BALLOTS
# ---------------------------------------------------------
with tab_audit:
    if not all_ballots:
        st.info("No ballots entered yet.")
    else:
        filter_choice = st.radio(
            "Filter ballots:",
            ["All", "Craig", "Jasmine", "Flagged Only"],
            horizontal=True,
        )

        filtered = all_ballots
        if filter_choice == "Craig":
            filtered = [b for b in all_ballots if b.get("counter_name") == "Craig"]
        elif filter_choice == "Jasmine":
            filtered = [b for b in all_ballots if b.get("counter_name") == "Jasmine"]
        elif filter_choice == "Flagged Only":
            filtered = [b for b in all_ballots if b.get("flagged")]

        if not filtered:
            st.info("No ballots match this filter.")
        else:
            ballot_map = {b["id"]: b for b in filtered}
            selected_id = st.selectbox(
                "Select a ballot to inspect, edit, or delete:",
                options=list(ballot_map.keys()),
                format_func=lambda row_id: (
                    f"{'🚩 ' if ballot_map[row_id].get('flagged') else ''}"
                    f"Ballot #{ballot_map[row_id]['seq_num']} "
                    f"(Entered by {ballot_map[row_id]['counter_name']})"
                    + (
                        f" — {ballot_map[row_id]['flag_note']}"
                        if ballot_map[row_id].get("flag_note")
                        else ""
                    )
                ),
            )

            target = ballot_map[selected_id]
            existing_votes = target.get("votes") or {}
            options_blank = [""] + EMPLOYEES

            with st.form(f"edit_form_{selected_id}"):
                st.subheader(f"Editing Ballot #{target['seq_num']} ({target['counter_name']})")
                ec1, ec2 = st.columns(2, gap="large")

                for idx, cat in enumerate(CATEGORIES):
                    tcol = ec1 if idx < 8 else ec2
                    with tcol:
                        st.markdown(f"**{cat['title']}**")
                        cur_val = existing_votes.get(cat["key"]) or ""
                        if cat["type"] == "single":
                            default_idx = (
                                options_blank.index(cur_val)
                                if cur_val in options_blank
                                else 0
                            )
                            st.selectbox(
                                label=cat["title"],
                                options=options_blank,
                                index=default_idx,
                                key=f"ed_{selected_id}_{cat['key']}",
                                label_visibility="collapsed",
                            )
                        else:
                            parts = [p.strip() for p in cur_val.split("&")] if cur_val else []
                            p1_cur = parts[0] if len(parts) >= 1 else ""
                            p2_cur = parts[1] if len(parts) >= 2 else ""
                            d1, d2 = st.columns(2)
                            with d1:
                                st.selectbox(
                                    label="Partner 1",
                                    options=options_blank,
                                    index=options_blank.index(p1_cur) if p1_cur in options_blank else 0,
                                    key=f"ed_{selected_id}_{cat['key']}_1",
                                    label_
