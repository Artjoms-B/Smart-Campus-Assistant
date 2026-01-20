from __future__ import annotations

from backend.db import conn_ctx, init_db, now_iso

SAMPLE_FAQS = [
    (
        "How do I find my class schedule?",
        "Check the university portal (Student Information System) under 'Timetable'. If you tell me your faculty and year, I can guide you to the right page.",
        "schedule,classes,portal,timetable",
    ),
    (
        "Where can I see lab availability?",
        "Lab availability is usually posted by the department. Try the department notice board/website or ask the lab technician. If you provide the lab name, I can help draft a request.",
        "labs,rooms,availability",
    ),
    (
        "How do I request IT support?",
        "Describe the issue (device, error message, and urgency). If it's not in the FAQ, a ticket can be created for the IT helpdesk.",
        "it,support,helpdesk",
    ),
    (
        "How do I get campus directions?",
        "Tell me your starting point and destination building/room. For official maps, check the university website's campus map section.",
        "directions,map,campus",
    ),

    (
        "How can I find my way around campus?",
        "Tell me your starting point and destination building/room. For official maps, check the university website's campus map section.",
        "directions,map,campus,navigation",
    ),
    (
        "Where can I find the campus map?",
        "Use the official campus map on the university website (Campus Map section). If you tell me where you are and where you need to go, I can guide you.",
        "directions,map,campus",
    ),

    (
        "What is the main campus address?",
        "Main Campus (demo): 1 University Avenue, Riga, LV-1010, Latvia.",
        "address,location,contact",
    ),
    (
        "What is the admissions office address?",
        "Admissions Office (demo): Building A, Room 101, 1 University Avenue, Riga, LV-1010.",
        "admissions,address,office,room",
    ),
    (
        "What is the administration room number?",
        "Administration (demo): Building A, Room 101.",
        "administration,office,room",
    ),
    (
        "Where is the administration office located?",
        "Administration (demo): Building A, Room 101 (near the main entrance).",
        "administration,office,room,location",
    ),
    (
        "Who is the head of administration?",
        "Head of Administration (demo): Anna Petrova. Office: Building A, Room 101.",
        "administration,staff,contacts",
    ),
    (
        "What are the IT helpdesk hours?",
        "IT Helpdesk hours (demo): Mon–Fri 09:00–18:00. Location: Building B, Room 204.",
        "it,support,hours,helpdesk,room",
    ),
    (
        "Where is the IT helpdesk located?",
        "IT Helpdesk (demo): Building B, Room 204.",
        "it,support,helpdesk,location,room",
    ),
    (
        "Where is the library?",
        "Library (demo): Building C, 2nd floor. Entrance from the central courtyard.",
        "library,location",
    ),
    (
        "What are the library opening hours?",
        "Library hours (demo): Mon–Fri 08:30–20:00, Sat 10:00–16:00, Sun closed.",
        "library,hours",
    ),
    (
        "Where can I print documents?",
        "Printing (demo): Self-service printers are in Building C, 1st floor lobby and Building D, Room 012.",
        "printing,services,location",
    ),
    (
        "How do I connect to campus Wi-Fi?",
        "Wi-Fi (demo): Connect to 'SCA-Campus'. Login with your student email and portal password.",
        "wifi,internet,network",
    ),
    (
        "Where is the student services office?",
        "Student Services (demo): Building A, Room 105.",
        "student,services,office,room",
    ),
    (
        "Where is the registrar's office?",
        "Registrar (demo): Building A, Room 108.",
        "registrar,office,room",
    ),
    (
        "Where can I get my student ID card?",
        "Student ID cards (demo): Student Services, Building A, Room 105. Bring a photo ID.",
        "student,id,services,room",
    ),
    (
        "Where is the lost and found?",
        "Lost & Found (demo): Security Desk, Building A, Room 001 (ground floor).",
        "lost,found,security,room",
    ),
    (
        "Where is the cafeteria?",
        "Cafeteria (demo): Building D, 1st floor.",
        "cafeteria,food,location",
    ),
    (
        "What are cafeteria hours?",
        "Cafeteria hours (demo): Mon–Fri 09:00–17:00.",
        "cafeteria,food,hours",
    ),
    (
        "Where is Building A?",
        "Building A (demo): Main entrance building on University Avenue. Administration and Student Services are inside.",
        "building,location,directions",
    ),
    (
        "Where is Building B?",
        "Building B (demo): Next to the main parking lot. IT Helpdesk is in Room 204.",
        "building,location,directions",
    ),
]

def main() -> None:
    init_db()

    ts = now_iso()

    with conn_ctx() as conn:
        for q, a, tags in SAMPLE_FAQS:
            existing = conn.execute(
                "SELECT id FROM faqs WHERE question = ? LIMIT 1",
                (q,),
            ).fetchone()

            if existing:
                conn.execute(
                    "UPDATE faqs SET answer = ?, tags = ? WHERE id = ?",
                    (a, tags, int(existing["id"])),
                )
            else:
                conn.execute(
                    "INSERT INTO faqs(question, answer, tags, created_at) VALUES (?, ?, ?, ?)",
                    (q, a, tags, ts),
                )

    print(f"Initialized DB and seeded/updated {len(SAMPLE_FAQS)} FAQs.")

if __name__ == "__main__":
    main()

