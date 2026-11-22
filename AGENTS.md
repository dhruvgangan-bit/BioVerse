# What is BioVerse ?

BioVerse is an AI biology study helper for Class 11-12 and first-year
college students in India. A student asks a question in chat and gets an
answer that comes only from real sources, explained at Class 11-12 level,
with the sources shown. Next to the chat is a 3D viewer (human anatomy and
molecules) that the chat controls, for example "show the left ventricle"
rotates and highlights it. The AI never creates 3D itself; it can only
trigger actions we built.

Rules:
- Do ONE small task at a time. Tell me your plan first.
- Never put secret keys in the code. Use a .env file.
- After each change, tell me how to run it and test it.
- Never delete files without asking me.
- Keep the code simple, with short comments.
- If you are not sure, ask me. Do not guess.
- The AI never creates 3D. It can only trigger actions I built.
- For every 3D model or paper I add, save its link, author and
  licence. Never use anything with a non-commercial (NC) licence.


- backend = Python FastAPI (chat, sources, answers)
- frontend = old Streamlit prototype (will be replaced by Next.js)
- web = new Next.js app (chat + 3D viewer)
