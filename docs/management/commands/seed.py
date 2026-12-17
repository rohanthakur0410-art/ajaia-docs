"""Create the review accounts and a small set of realistic documents.

Idempotent: running it twice leaves existing accounts and documents alone, so
it is safe in a deploy hook.
"""

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from docs.models import Document, Share

PASSWORD = "ajaia-demo"

PEOPLE = [
    ("rohan", "Rohan", "Thakur", "rohan@ajaia-demo.test"),
    ("priya", "Priya", "Menon", "priya@ajaia-demo.test"),
    ("arjun", "Arjun", "Rao", "arjun@ajaia-demo.test"),
]

DOCUMENTS = [
    {
        "owner": "rohan",
        "title": "Onboarding email rewrite",
        "content": (
            "<h2>What we are changing</h2>"
            "<p>The current welcome email explains the product before it explains the problem. "
            "New accounts read the first two lines and stop. The rewrite leads with the task the "
            "person signed up to finish, then offers one next step.</p>"
            "<p><strong>Rule for every variant:</strong> one idea per paragraph, no feature names in "
            "the first sentence.</p>"
            "<h2>Draft structure</h2>"
            "<ol><li>Name the job they came to do.</li>"
            "<li>Show the shortest path to doing it.</li>"
            "<li>Offer one thing to click.</li></ol>"
            "<blockquote>If a line cannot be said out loud in one breath, cut it in half.</blockquote>"
        ),
        "shares": [("priya", "edit"), ("arjun", "view")],
    },
    {
        "owner": "priya",
        "title": "Support themes, week 50",
        "content": (
            "<p>Twelve conversations tagged this week. Grouped by what the person was actually "
            "trying to do, not by which screen they mentioned.</p>"
            "<h2>1. Imports that silently drop formatting</h2>"
            "<p>Four reports. All of them uploaded a Word file with numbered lists and got plain "
            "paragraphs back. Nothing in the UI says what the importer keeps.</p>"
            "<h2>2. Sharing to the wrong person</h2>"
            "<p>Three reports, all from people with two accounts. The picker shows usernames but not "
            "display names, so similar handles are easy to confuse.</p>"
            "<h2>3. Lost edits after a refresh</h2>"
            "<p>Two reports. Both were editing on a train with a weak connection.</p>"
            "<p><em>Next step:</em> ask engineering which of these three is cheapest to fix.</p>"
        ),
        "shares": [("rohan", "edit")],
    },
    {
        "owner": "rohan",
        "title": "Interview notes: backend pairing",
        "content": (
            "<h2>Candidate</h2>"
            "<p>Four years, mostly Django and a little Go. Spoke clearly about a migration they "
            "regretted and what they would do differently.</p>"
            "<h2>Signals</h2>"
            "<ul><li>Asked what the team argues about before asking about the stack.</li>"
            "<li>Wrote the failing test first without being prompted.</li>"
            "<li>Named a tradeoff without being asked for one.</li></ul>"
            "<h2>Concern</h2>"
            "<p>Has not worked with a frontend framework in two years. Worth checking how much that "
            "matters for this role before the next round.</p>"
        ),
        "shares": [],
    },
    {
        "owner": "arjun",
        "title": "Q1 priorities draft",
        "content": (
            "<p>Three things we can finish by the end of the quarter, and two we should stop "
            "pretending we will get to.</p>"
            "<h2>Finish</h2>"
            "<ol><li>Import parity for the four document types people actually upload.</li>"
            "<li>A sharing model that a new user can understand without a help article.</li>"
            "<li>Autosave that survives a dropped connection.</li></ol>"
            "<h2>Stop</h2>"
            "<ul><li>Real-time cursors. Nobody has asked for them twice.</li>"
            "<li>The template gallery. It has been empty for a quarter.</li></ul>"
        ),
        "shares": [("rohan", "view")],
    },
]


class Command(BaseCommand):
    help = "Seed review accounts and sample documents."

    def handle(self, *args, **options):
        users = {}
        for username, first, last, email in PEOPLE:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first, "last_name": last, "email": email},
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
                self.stdout.write(f"created user {username}")
            users[username] = user

        made = 0
        for spec in DOCUMENTS:
            owner = users[spec["owner"]]
            if Document.objects.filter(title=spec["title"], owner=owner).exists():
                continue
            doc = Document.objects.create(
                owner=owner, title=spec["title"], content=spec["content"]
            )
            for username, permission in spec["shares"]:
                Share.objects.get_or_create(
                    document=doc, user=users[username], defaults={"permission": permission}
                )
            made += 1
        self.stdout.write(f"seed complete: {made} document(s) created")
