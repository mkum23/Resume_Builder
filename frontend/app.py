
import streamlit as st
import requests

st.markdown(
    """
    <style>
    body {
        background: linear-gradient(135deg, #ff9a56 0%, #ffd276 35%, #60a5ff 65%, #1d4ed8 100%);
        color: #111;
    }
    .css-18e3th9 {
        background-color: rgba(255, 255, 255, 0.82);
        backdrop-filter: blur(12px);
    }
    .css-1d391kg {
        background: transparent;
    }
    .stButton>button {
        color: #111;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Resume Screening Agent")

API = "http://127.0.0.1:8000"

cv = st.file_uploader("Upload Candidate CV", type=["pdf", "docx"])
jd_file = st.file_uploader("Upload Job Description (attachment)", type=["pdf", "docx", "txt"])
jd_text = st.text_area("Or paste Job Description text", height=200)


def _build_payload():
    files = {"cv": cv}
    data = {}
    if jd_file:
        files["jd"] = jd_file
    elif jd_text and jd_text.strip():
        data["jd_text"] = jd_text
    return files, data


if st.button("Download PDF Report"):
    if cv and (jd_file or (jd_text and jd_text.strip())):
        files, data = _build_payload()
        r = requests.post(f"{API}/report/pdf", files=files, data=data)
        st.download_button(
            "Click to Download PDF",
            data=r.content,
            file_name="screening_report.pdf",
            mime="application/pdf"
        )
    else:
        st.warning("Please upload CV and provide JD as either a file or pasted text before downloading the PDF report.")

if st.button("Download Excel Report"):
    if cv and (jd_file or (jd_text and jd_text.strip())):
        files, data = _build_payload()
        r = requests.post(f"{API}/report/excel", files=files, data=data)
        st.download_button(
            "Click to Download Excel",
            data=r.content,
            file_name="screening_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    else:
        st.warning("Please upload CV and provide JD as either a file or pasted text before downloading the Excel report.")

if st.button("View Recent Audit Logs"):
    r = requests.get(f"{API}/audit/recent?limit=20").json()
    st.dataframe(r)

if st.button("Analyze (Extract Structured Data)"):
    if cv and (jd_file or (jd_text and jd_text.strip())):
        files, data = _build_payload()
        resp = requests.post("http://127.0.0.1:8000/score", files=files, data=data)
        data = resp.json()

        # Display CV Last Author information
        if data.get("cv_last_author"):
            st.info(f"📄 **Last Author:** {data['cv_last_author']}")
        else:
            st.info("📄 **Last Author:** Not available in document metadata")

        st.subheader("✅ Candidate Profile (Extracted)")
        st.json(data["candidate"])

        st.subheader("✅ JD Profile (Extracted)")
        st.json(data["jd"])

        if "match_analysis" in data and data["match_analysis"]:
            st.subheader("🎯 Match Analysis & Scoring")
            
            match = data["match_analysis"]
            
            # Overall score with color coding
            overall_score = match["overall_score"]
            if overall_score >= 80:
                st.success(f"Overall Match Score: {overall_score:.1f}/100")
            elif overall_score >= 60:
                st.warning(f"Overall Match Score: {overall_score:.1f}/100")
            else:
                st.error(f"Overall Match Score: {overall_score:.1f}/100")
            
            # Detailed scores
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Skill Match", f"{match['skill_match_score']:.1f}/100")
            with col2:
                st.metric("Experience Match", f"{match['experience_match_score']:.1f}/100")
            with col3:
                st.metric("Domain Match", f"{match['domain_match_score']:.1f}/100")
            
            # Summary
            st.info(f"Summary: {match['summary']}")
            
            # Skills breakdown
            if match.get("skills_matched"):
                st.subheader("Skills Analysis")
                skills_df = []
                for skill in match["skills_matched"]:
                    status = "✅ Has" if skill["candidate_has"] else "❌ Missing"
                    req_type = "Must-have" if skill["required"] else "Good-to-have"
                    skills_df.append({
                        "Skill": skill["skill"],
                        "Status": status,
                        "Type": req_type
                    })
                st.table(skills_df)
            
            # Additional details
            if match.get("missing_must_have_skills"):
                st.warning(f"Missing must-have skills: {', '.join(match['missing_must_have_skills'])}")
            
            if match.get("bonus_skills"):
                st.success(f"Bonus skills: {', '.join(match['bonus_skills'][:5])}")
            
            if match.get("experience_gap"):
                st.info(f"Experience: {match['experience_gap']}")
            
            if match.get("domain_alignment"):
                st.info(f"Domain alignment: {', '.join(match['domain_alignment'])}")

        if "screening_plan" in data and data["screening_plan"]:
            st.subheader("🧪 L1 Technical Screening Plan")

            plan = data["screening_plan"]

            st.write("**Screening Type:**", plan["screening_type"])
            st.write("**Estimated Duration:**", plan["estimated_duration_minutes"], "minutes")
            st.write("**Focus Areas:**", ", ".join(plan["focus_areas"]))

            st.markdown("### Interview Questions")
            for i, q in enumerate(plan["questions"], 1):
                st.markdown(f"**{i}. {q['category']}**" + (f" – {q.get('skill','')}" if q.get('skill') else ""))
                st.write("**Q:**", q["question"])
                st.caption(f"**Expected:** {q['expected_answer']}")
                st.markdown("---")

        if data.get("warnings"):
            st.warning("Warnings: " + "; ".join(data["warnings"]))
    else:
        st.warning("Please upload both CV and JD.")
