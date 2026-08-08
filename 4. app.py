import json
from datetime import datetime

import pandas as pd
import streamlit as st

from database import (
    init_db,
    add_email,
    get_emails,
    get_email,
    save_analysis,
    mark_read,
    delete_email,
    clear_database
)

from ai_engine import (
    analyze_with_ai,
    generate_reply
)


# ---------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------

st.set_page_config(
    page_title="MailMind AI",
    page_icon="📧",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ---------------------------------------------------------
# CUSTOM CSS
# ---------------------------------------------------------

st.markdown(
    """
    <style>

    .main {
        background-color: #f8fafc;
    }

    .email-card {
        padding: 18px;
        border-radius: 12px;
        background: white;
        border: 1px solid #e5e7eb;
        margin-bottom: 10px;
    }

    .high {
        color: #dc2626;
        font-weight: 700;
    }

    .medium {
        color: #d97706;
        font-weight: 700;
    }

    .low {
        color: #16a34a;
        font-weight: 700;
    }

    .metric-card {
        padding: 20px;
        border-radius: 12px;
        background: white;
        border: 1px solid #e5e7eb;
        text-align: center;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ---------------------------------------------------------
# INITIALIZATION
# ---------------------------------------------------------

init_db()


# ---------------------------------------------------------
# DEMO EMAILS
# ---------------------------------------------------------

def create_demo_emails():

    if get_emails():
        return

    demo_emails = [

        {
            "sender": "manager@company.com",
            "subject": "URGENT: Project proposal review",
            "body": """
Hi,

Please review the final project proposal and send me your feedback
before Friday at 5 PM. We need to submit the final version to the client
after your approval.

Thanks,
Sarah
"""
        },

        {
            "sender": "professor@university.edu",
            "subject": "Assignment submission reminder",
            "body": """
Hello students,

This is a reminder that Assignment 3 must be submitted by Monday,
August 17. Please upload your PDF through the student portal.

Regards,
Professor Smith
"""
        },

        {
            "sender": "newsletter@shopping.com",
            "subject": "50% OFF — Limited Time Offer!",
            "body": """
Don't miss our biggest sale of the year!

Get up to 50% off selected products.
Shop now and save big.

Unsubscribe from this newsletter.
"""
        },

        {
            "sender": "security-alert@example.com",
            "subject": "Your account will be suspended",
            "body": """
Your account has been flagged for suspicious activity.

Verify your password immediately by clicking the link below.
Failure to verify your account within 24 hours will result in suspension.

Click here to verify your account.
"""
        },

        {
            "sender": "client@example.com",
            "subject": "Meeting confirmation",
            "body": """
Hi,

Just confirming our meeting tomorrow at 3 PM to discuss the
new product requirements.

Please let me know if that time still works for you.

Best,
John
"""
        },

        {
            "sender": "friend@example.com",
            "subject": "Dinner this weekend?",
            "body": """
Hey!

Are you free for dinner this Saturday?
Let me know what time works for you.

Cheers!
"""
        }
    ]

    for email in demo_emails:
        add_email(
            sender=email["sender"],
            subject=email["subject"],
            body=email["body"]
        )


# ---------------------------------------------------------
# HELPERS
# ---------------------------------------------------------

def get_analysis(email):

    if not email.get("analysis"):
        return None

    try:
        return json.loads(email["analysis"])
    except Exception:
        return None


def priority_icon(priority):

    return {
        "high": "🔴",
        "medium": "🟠",
        "low": "🟢"
    }.get(priority, "⚪")


def analyze_email(email):

    analysis = analyze_with_ai(
        sender=email["sender"],
        subject=email["subject"],
        body=email["body"]
    )

    save_analysis(
        email["id"],
        analysis
    )

    return analysis


def render_analysis(analysis):

    if not analysis:
        st.info("This email has not been analyzed yet.")
        return

    # Summary
    st.subheader("📝 AI Summary")

    st.info(
        analysis.get(
            "summary",
            "No summary available."
        )
    )

    # Priority and category
    col1, col2, col3 = st.columns(3)

    priority = analysis.get("priority", "medium")

    with col1:
        st.metric(
            "Priority",
            f"{priority_icon(priority)} {priority.upper()}"
        )

    with col2:
        st.metric(
            "Category",
            analysis.get("category", "other").title()
        )

    with col3:
        reply_needed = analysis.get("reply_needed", False)

        st.metric(
            "Reply Required",
            "Yes" if reply_needed else "No"
        )

    # Tasks
    st.subheader("✅ Action Items")

    tasks = analysis.get("tasks", [])

    if tasks:

        for task in tasks:

            task_name = task.get("task", "Unknown task")
            deadline = task.get("deadline")

            if deadline:
                st.checkbox(
                    f"{task_name} — 📅 {deadline}",
                    key=f"task_{hash(task_name)}"
                )
            else:
                st.checkbox(
                    task_name,
                    key=f"task_{hash(task_name)}"
                )

    else:
        st.success("No actionable tasks detected.")

    # Deadlines
    st.subheader("📅 Deadlines")

    deadlines = analysis.get("deadlines", [])

    if deadlines:

        for deadline in deadlines:
            st.warning(
                f"**{deadline.get('description', 'Deadline')}** — "
                f"{deadline.get('date', 'Unknown')}"
            )

    else:
        st.write("No deadlines detected.")

    # Meetings
    st.subheader("🗓️ Meetings")

    meetings = analysis.get("meetings", [])

    if meetings:

        for meeting in meetings:

            st.info(
                f"📅 **{meeting.get('title', 'Meeting')}**\n\n"
                f"Date: {meeting.get('date', 'Not specified')}\n\n"
                f"Time: {meeting.get('time', 'Not specified')}"
            )

    else:
        st.write("No meetings detected.")

    # Security
    st.subheader("🛡️ Security Analysis")

    spam = analysis.get("spam", {})
    phishing = analysis.get("phishing", {})

    security_col1, security_col2 = st.columns(2)

    with security_col1:

        if spam.get("is_spam"):
            st.error(
                f"🚨 Possible spam\n\n"
                f"Confidence: {spam.get('confidence', 0) * 100:.0f}%\n\n"
                f"{spam.get('reason', '')}"
            )
        else:
            st.success("✅ No strong spam indicators.")

    with security_col2:

        if phishing.get("is_phishing"):
            st.error(
                f"🚨 Possible phishing\n\n"
                f"Confidence: {phishing.get('confidence', 0) * 100:.0f}%\n\n"
                f"{phishing.get('reason', '')}"
            )
        else:
            st.success("✅ No strong phishing indicators.")

    # Sentiment
    st.subheader("😊 Sentiment")

    sentiment = analysis.get(
        "sentiment",
        "neutral"
    )

    sentiment_icon = {
        "positive": "😊",
        "neutral": "😐",
        "negative": "😞",
        "urgent": "🚨"
    }.get(sentiment, "😐")

    st.write(
        f"{sentiment_icon} **{sentiment.title()}**"
    )


# ---------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------

st.sidebar.title("📧 MailMind AI")

st.sidebar.caption(
    "Your AI-powered email intelligence assistant"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "📥 Inbox",
        "📊 Dashboard",
        "✅ Tasks",
        "➕ Add Email"
    ]
)

st.sidebar.divider()

if st.sidebar.button("Load Demo Emails"):

    create_demo_emails()

    st.success("Demo emails loaded.")
    st.rerun()

if st.sidebar.button("Clear All Emails"):

    clear_database()

    st.warning("All emails deleted.")
    st.rerun()


# ---------------------------------------------------------
# INBOX
# ---------------------------------------------------------

if page == "📥 Inbox":

    st.title("📥 Smart Inbox")

    emails = get_emails()

    if not emails:

        st.info(
            "Your inbox is empty. Click 'Load Demo Emails' "
            "from the sidebar."
        )

        st.stop()

    # Search
    search = st.text_input(
        "🔍 Search emails",
        placeholder="Search sender, subject, or content..."
    )

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        priority_filter = st.selectbox(
            "Priority",
            ["All", "High", "Medium", "Low"]
        )

    with col2:
        category_filter = st.selectbox(
            "Category",
            [
                "All",
                "Work",
                "Education",
                "Finance",
                "Personal",
                "Marketing",
                "Social",
                "Travel",
                "Security",
                "Other"
            ]
        )

    with col3:
        security_filter = st.selectbox(
            "Security",
            [
                "All",
                "Spam",
                "Phishing",
                "Safe"
            ]
        )

    filtered = []

    for email in emails:

        analysis = get_analysis(email)

        search_text = (
            email["sender"]
            + " "
            + email["subject"]
            + " "
            + email["body"]
        ).lower()

        if search and search.lower() not in search_text:
            continue

        if priority_filter != "All":

            if not analysis:
                continue

            if analysis.get("priority") != priority_filter.lower():
                continue

        if category_filter != "All":

            if not analysis:
                continue

            if analysis.get("category") != category_filter.lower():
                continue

        if security_filter != "All":

            if not analysis:
                continue

            spam = analysis.get("spam", {}).get("is_spam", False)
            phishing = analysis.get("phishing", {}).get(
                "is_phishing",
                False
            )

            if security_filter == "Spam" and not spam:
                continue

            if security_filter == "Phishing" and not phishing:
                continue

            if security_filter == "Safe" and (spam or phishing):
                continue

        filtered.append(email)

    st.write(
        f"Showing **{len(filtered)}** emails"
    )

    # Email list
    for email in filtered:

        analysis = get_analysis(email)

        if analysis:
            priority = analysis.get(
                "priority",
                "medium"
            )
        else:
            priority = "medium"

        spam = False
        phishing = False

        if analysis:

            spam = analysis.get(
                "spam",
                {}
            ).get("is_spam", False)

            phishing = analysis.get(
                "phishing",
                {}
            ).get("is_phishing", False)

        with st.container(border=True):

            col1, col2, col3 = st.columns(
                [0.08, 0.72, 0.20]
            )

            with col1:
                st.write(
                    priority_icon(priority)
                )

            with col2:

                st.markdown(
                    f"### {email['subject']}"
                )

                st.caption(
                    f"From: {email['sender']}"
                )

                if analysis:
                    st.write(
                        analysis.get(
                            "summary",
                            email["body"][:150]
                        )
                    )
                else:
                    st.write(
                        email["body"][:150]
                    )

                badges = []

                if spam:
                    badges.append("🚨 SPAM")

                if phishing:
                    badges.append("🛡️ PHISHING")

                if analysis and analysis.get("reply_needed"):
                    badges.append("↩️ REPLY")

                if badges:
                    st.write(
                        " ".join(badges)
                    )

            with col3:

                if st.button(
                    "Open",
                    key=f"open_{email['id']}"
                ):
                    st.session_state[
                        "selected_email"
                    ] = email["id"]

    # Selected email
    if "selected_email" in st.session_state:

        email_id = st.session_state[
            "selected_email"
        ]

        email = get_email(email_id)

        if email:

            st.divider()

            st.title(
                email["subject"]
            )

            st.caption(
                f"From: {email['sender']}"
            )

            st.write(email["body"])

            st.divider()

            analysis = get_analysis(email)

            if st.button(
                "🤖 Analyze Email",
                type="primary"
            ):

                with st.spinner(
                    "AI is analyzing the email..."
                ):

                    analysis = analyze_email(
                        email
                    )

                st.success(
                    "Email analyzed successfully!"
                )

                st.rerun()

            if analysis:
                render_analysis(analysis)

                st.divider()

                # Smart reply
                st.subheader(
                    "🤖 Smart Reply"
                )

                tone = st.selectbox(
                    "Reply style",
                    [
                        "professional",
                        "friendly",
                        "concise"
                    ],
                    key="reply_tone"
                )

                if st.button(
                    "✨ Generate Reply"
                ):

                    with st.spinner(
                        "Generating reply..."
                    ):

                        reply = generate_reply(
                            sender=email["sender"],
                            subject=email["subject"],
                            body=email["body"],
                            analysis=analysis,
                            tone=tone
                        )

                    st.session_state[
                        "generated_reply"
                    ] = reply

                if "generated_reply" in st.session_state:

                    reply = st.text_area(
                        "Suggested Reply",
                        value=st.session_state[
                            "generated_reply"
                        ],
                        height=180
                    )

                    st.download_button(
                        "📋 Download Reply",
                        reply,
                        file_name="email_reply.txt"
                    )

            if st.button(
                "🗑️ Delete Email",
                key=f"delete_{email_id}"
            ):

                delete_email(email_id)

                del st.session_state[
                    "selected_email"
                ]

                st.rerun()


# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------

elif page == "📊 Dashboard":

    st.title("📊 Email Intelligence Dashboard")

    emails = get_emails()

    if not emails:

        st.info(
            "Load demo emails to see dashboard statistics."
        )

        st.stop()

    analyses = [
        get_analysis(email)
        for email in emails
        if get_analysis(email)
    ]

    total = len(emails)

    high = sum(
        1 for a in analyses
        if a.get("priority") == "high"
    )

    medium = sum(
        1 for a in analyses
        if a.get("priority") == "medium"
    )

    low = sum(
        1 for a in analyses
        if a.get("priority") == "low"
    )

    spam = sum(
        1 for a in analyses
        if a.get("spam", {}).get("is_spam")
    )

    phishing = sum(
        1 for a in analyses
        if a.get("phishing", {}).get("is_phishing")
    )

    reply_needed = sum(
        1 for a in analyses
        if a.get("reply_needed")
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "📧 Total Emails",
        total
    )

    c2.metric(
        "🔴 High Priority",
        high
    )

    c3.metric(
        "↩️ Replies Needed",
        reply_needed
    )

    c4.metric(
        "🚨 Security Alerts",
        spam + phishing
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader(
            "Priority Distribution"
        )

        priority_data = pd.DataFrame({
            "Priority": [
                "High",
                "Medium",
                "Low"
            ],
            "Emails": [
                high,
                medium,
                low
            ]
        })

        st.bar_chart(
            priority_data.set_index(
                "Priority"
            )
        )

    with right:

        st.subheader(
            "Category Distribution"
        )

        categories = {}

        for analysis in analyses:

            category = analysis.get(
                "category",
                "other"
            )

            categories[category] = (
                categories.get(category, 0) + 1
            )

        if categories:

            category_df = pd.DataFrame({
                "Category": list(categories.keys()),
                "Emails": list(categories.values())
            })

            st.bar_chart(
                category_df.set_index(
                    "Category"
                )
            )

    st.divider()

    st.subheader(
        "🛡️ Security Overview"
    )

    sec1, sec2 = st.columns(2)

    with sec1:

        if spam:
            st.error(
                f"🚨 {spam} possible spam email(s)"
            )
        else:
            st.success(
                "No spam detected."
            )

    with sec2:

        if phishing:
            st.error(
                f"🚨 {phishing} possible phishing email(s)"
            )
        else:
            st.success(
                "No phishing detected."
            )


# ---------------------------------------------------------
# TASKS
# ---------------------------------------------------------

elif page == "✅ Tasks":

    st.title("✅ Action Center")

    emails = get_emails()

    all_tasks = []

    for email in emails:

        analysis = get_analysis(email)

        if not analysis:
            continue

        for task in analysis.get(
            "tasks",
            []
        ):

            all_tasks.append({
                "email": email["subject"],
                "sender": email["sender"],
                "task": task.get(
                    "task",
                    ""
                ),
                "deadline": task.get(
                    "deadline"
                )
            })

    if not all_tasks:

        st.success(
            "No tasks found. Analyze some emails first."
        )

    else:

        st.write(
            f"**{len(all_tasks)} actionable items found.**"
        )

        for index, task in enumerate(all_tasks):

            with st.container(border=True):

                completed = st.checkbox(
                    task["task"],
                    key=f"complete_{index}"
                )

                st.caption(
                    f"📧 {task['email']}"
                )

                if task["deadline"]:
                    st.warning(
                        f"📅 Deadline: {task['deadline']}"
                    )

                if completed:
                    st.success(
                        "Task completed!"
                    )


# ---------------------------------------------------------
# ADD EMAIL
# ---------------------------------------------------------

elif page == "➕ Add Email":

    st.title("➕ Add Email")

    st.write(
        "Add an email manually and let the AI analyze it."
    )

    with st.form("email_form"):

        sender = st.text_input(
            "Sender",
            placeholder="person@example.com"
        )

        subject = st.text_input(
            "Subject"
        )

        body = st.text_area(
            "Email Body",
            height=300
        )

        submitted = st.form_submit_button(
            "📨 Add Email",
            type="primary"
        )

        if submitted:

            if not sender or not subject or not body:

                st.error(
                    "Please fill in all fields."
                )

            else:

                email_id = add_email(
                    sender=sender,
                    subject=subject,
                    body=body
                )

                st.success(
                    f"Email added successfully. ID: {email_id}"
                )

                st.info(
                    "Open Inbox and click 'Analyze Email' "
                    "to process it with AI."
                )