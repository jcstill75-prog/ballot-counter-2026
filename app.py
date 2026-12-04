import json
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
COUNTERS = {
    "Craig": "C",
    "Jasmine": "J",
}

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
    return res.data or []


def get_next_ballot_number(ballots: list[dict], prefix: str) -> int:
    nums = [b["ballot_number"] for b in ballots if b.get("counter_prefix") == prefix]
    return (max(nums) + 1) if nums else 1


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

top_c1, top_c2, top_c3 = st.columns([2, 2, 3])
with top_c1:
    active_counter = st.radio(
        "Who is counting on this laptop?",
        options=list(COUNTERS.keys()),
        horizontal=True,
    )
prefix = COUNTERS[active_counter]
next_num = get_next_ballot_number(all_ballots, prefix)
next_ballot_id = f"{prefix}-{next_num:02d}"

craig_count = sum(1 for b in all_ballots if b["counter_prefix"] == "C")
jasmine_count = sum(1 for b in all_ballots if b["counter_prefix"] == "J")
flagged_count = sum(1 for b in all_ballots if b.get("flagged"))

with top_c2:
    st.metric(
        label="Next Sheet ID (Write on Paper)",
        value=next_ballot_id,
    )
with top_c3:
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
        f"**Active Sheet ID: `{next_ballot_id}`** — Write **`{next_ballot_id}`** in the top-right corner of the physical ballot, enter the picks below (leave blank if skipped), and click **Save & Next Ballot**."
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
                f"✅ Save {next_ballot_id} & Next Ballot",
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

        # Re-fetch right before insert in case of rapid clicks
        latest_ballots = fetch_all_ballots()
        safe_num = get_next_ballot_number(latest_ballots, prefix)
        safe_id = f"{prefix}-{safe_num:02d}"

        record = {
            "ballot_id": safe_id,
            "counter_name": active_counter,
            "counter_prefix": prefix,
            "ballot_number": safe_num,
            "votes": votes_payload,
            "flagged": bool(flagged),
            "flag_note": flag_note.strip(),
        }

        try:
            get_supabase().table("award_ballots").insert(record).execute()
            reset_entry_form()
            st.toast(f"Saved ballot {safe_id}!", icon="✅")
            st.rerun()
        except Exception as e:
            st.error(f"Error saving ballot {safe_id}: {e}")


# ---------------------------------------------------------
# TAB 2: AUDIT & EDIT BALLOTS
# ---------------------------------------------------------
with tab_audit:
    if not all_ballots:
        st.info("No ballots entered yet.")
    else:
        filter_choice = st.radio(
            "Filter ballots:",
            ["All", "Craig (C)", "Jasmine (J)", "Flagged Only"],
            horizontal=True,
        )

        filtered = all_ballots
        if filter_choice == "Craig (C)":
            filtered = [b for b in all_ballots if b["counter_prefix"] == "C"]
        elif filter_choice == "Jasmine (J)":
            filtered = [b for b in all_ballots if b["counter_prefix"] == "J"]
        elif filter_choice == "Flagged Only":
            filtered = [b for b in all_ballots if b.get("flagged")]

        if not filtered:
            st.info("No ballots match this filter.")
        else:
            ballot_map = {b["ballot_id"]: b for b in filtered}
            selected_id = st.selectbox(
                "Select a ballot ID to inspect, edit, or delete:",
                options=list(ballot_map.keys()),
                format_func=lambda bid: (
                    f"{'🚩 ' if ballot_map[bid].get('flagged') else ''}{bid} "
                    f"({ballot_map[bid]['counter_name']})"
                    + (
                        f" — {ballot_map[bid]['flag_note']}"
                        if ballot_map[bid].get("flag_note")
                        else ""
                    )
                ),
            )

            target = ballot_map[selected_id]
            existing_votes = target.get("votes") or {}
            options_blank = [""] + EMPLOYEES

            with st.form(f"edit_form_{selected_id}"):
                st.subheader(f"Editing Ballot `{selected_id}`")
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
                                    label_visibility="collapsed",
                                )
                            with d2:
                                st.selectbox(
                                    label="Partner 2",
                                    options=options_blank,
                                    index=options_blank.index(p2_cur) if p2_cur in options_blank else 0,
                                    key=f"ed_{selected_id}_{cat['key']}_2",
                                    label_visibility="collapsed",
                                )

                st.divider()
                ef1, ef2 = st.columns([1, 3])
                with ef1:
                    ed_flagged = st.checkbox(
                        "🚩 Flagged",
                        value=bool(target.get("flagged")),
                        key=f"ed_flag_{selected_id}",
                    )
                with ef2:
                    ed_note = st.text_input(
                        "Flag note",
                        value=target.get("flag_note") or "",
                        key=f"ed_note_{selected_id}",
                        label_visibility="collapsed",
                    )

                u_col, del_col, _ = st.columns([2, 2, 3])
                with u_col:
                    update_btn = st.form_submit_button(
                        "💾 Save Changes", type="primary", use_container_width=True
                    )
                with del_col:
                    delete_btn = st.form_submit_button(
                        "🗑️ Delete Ballot", use_container_width=True
                    )

            if update_btn:
                updated_votes = {}
                for cat in CATEGORIES:
                    if cat["type"] == "single":
                        v = st.session_state.get(f"ed_{selected_id}_{cat['key']}", "").strip()
                        updated_votes[cat["key"]] = v if v else None
                    else:
                        p1 = st.session_state.get(f"ed_{selected_id}_{cat['key']}_1", "")
                        p2 = st.session_state.get(f"ed_{selected_id}_{cat['key']}_2", "")
                        updated_votes[cat["key"]] = format_duo(p1, p2)

                get_supabase().table("award_ballots").update({
                    "votes": updated_votes,
                    "flagged": bool(ed_flagged),
                    "flag_note": ed_note.strip(),
                }).eq("ballot_id", selected_id).execute()
                st.toast(f"Updated {selected_id}", icon="💾")
                st.rerun()

            if delete_btn:
                get_supabase().table("award_ballots").delete().eq("ballot_id", selected_id).execute()
                st.toast(f"Deleted {selected_id}", icon="🗑️")
                st.rerun()


# ---------------------------------------------------------
# TAB 3: LIVE RESULTS & EXPORT
# ---------------------------------------------------------
with tab_results:
    if not all_ballots:
        st.info("Enter at least one ballot to see live results.")
    else:
        summary_rows = []
        raw_export_rows = []

        # Build flat raw table for CSV audit export
        for b in all_ballots:
            row = {
                "ballot_id": b["ballot_id"],
                "counter": b["counter_name"],
                "flagged": b.get("flagged", False),
                "flag_note": b.get("flag_note", ""),
            }
            vmap = b.get("votes") or {}
            for cat in CATEGORIES:
                row[cat["title"]] = vmap.get(cat["key"]) or ""
            raw_export_rows.append(row)

        # Build category leaderboard
        for cat in CATEGORIES:
            counts = Counter()
            for b in all_ballots:
                val = (b.get("votes") or {}).get(cat["key"])
                if val:
                    counts[val] += 1

            total_votes = sum(counts.values())
            if not counts:
                summary_rows.append({
                    "Category": cat["title"],
                    "1st Place": "—",
                    "1st Votes": 0,
                    "Runner-Up": "—",
                    "2nd Votes": 0,
                    "Total Cast": 0,
                    "Status": "No votes",
                })
                continue

            ranked = counts.most_common()
            top_score = ranked[0][1]
            top_winners = [name for name, sc in ranked if sc == top_score]

            if len(top_winners) > 1:
                first_place_str = " / ".join(top_winners)
                status_str = f"TIE ({len(top_winners)}-way)"
                remaining = [(n, s) for n, s in ranked if s < top_score]
            else:
                first_place_str = top_winners[0]
                status_str = "Clear Leader"
                remaining = ranked[1:]

            if remaining:
                sec_score = remaining[0][1]
                sec_winners = [name for name, sc in remaining if sc == sec_score]
                runner_up_str = " / ".join(sec_winners)
                runner_up_votes = sec_score
            else:
                runner_up_str = "—"
                runner_up_votes = 0

            summary_rows.append({
                "Category": cat["title"],
                "1st Place": first_place_str,
                "1st Votes": top_score,
                "Runner-Up": runner_up_str,
                "2nd Votes": runner_up_votes,
                "Total Cast": total_votes,
                "Status": status_str,
            })

        summary_df = pd.DataFrame(summary_rows)
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

        st.subheader("Full Vote Breakdown by Category")
        for cat in CATEGORIES:
            counts = Counter()
            for b in all_ballots:
                val = (b.get("votes") or {}).get(cat["key"])
                if val:
                    counts[val] += 1
            if counts:
                with st.expander(f"{cat['title']} ({sum(counts.values())} votes)"):
                    cat_df = pd.DataFrame(
                        counts.most_common(), columns=["Nominee", "Votes"]
                    )
                    st.dataframe(cat_df, use_container_width=True, hide_index=True)

        st.divider()
        exp1, exp2 = st.columns(2)
        with exp1:
            st.download_button(
                "📥 Download Winner Summary (CSV)",
                data=summary_df.to_csv(index=False).encode("utf-8"),
                file_name="awards_winner_summary.csv",
                mime="text/csv",
                use_container_width=True,
            )
        with exp2:
            raw_df = pd.DataFrame(raw_export_rows)
            st.download_button(
                "📥 Download All Individual Ballots (CSV)",
                data=raw_df.to_csv(index=False).encode("utf-8"),
                file_name="awards_all_ballots.csv",
                mime="text/csv",
                use_container_width=True,
            )
