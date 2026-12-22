# Quote collection API code:
from fastapi import FastAPI, Depends, HTTPException
from sqlmodel import Session, select
from contextlib import asynccontextmanager
from groq import Groq
from dotenv import load_dotenv

from database import create_db, get_session
from schema import Quote, QuoteCreate, QuoteResponse, ExplainResponse

load_dotenv()
client = Groq()  # GROQ_API_KEY .env se read karega


# ── Groq explain function ────────────────────────────────────────
def explain_quote(quote_text: str, author: str) -> str:
    prompt = (
        f'Explain this quote in very simple, easy-to-understand words (2-3 sentences):\n\n'
        f'"{quote_text}" — {author}'
    )
    response = client.chat.completions.create(
        model="llama3-8b-8192",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300,
    )
    return response.choices[0].message.content


# ── Lifespan: create DB on startup ──────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db()
    yield

app = FastAPI(
    title="📚 Quote Collection API",
    description="Save inspiring quotes and get AI explanations.",
    version="1.0.0",
    lifespan=lifespan,
)


# ── 1. POST /quotes  →  Add a new quote ─────────────────────────
@app.post("/quotes", response_model=QuoteResponse, status_code=201)
def create_quote(
    data: QuoteCreate,
    session: Session = Depends(get_session),
):
    quote = Quote(**data.model_dump())
    session.add(quote)
    session.commit()
    session.refresh(quote)
    return quote


# ── 2. GET /quotes  →  List all quotes ──────────────────────────
@app.get("/quotes", response_model=list[QuoteResponse])
def get_quotes(session: Session = Depends(get_session)):
    quotes = session.exec(select(Quote)).all()
    return quotes


# ── 3. GET /quotes/{id}  →  Get single quote ────────────────────
@app.get("/quotes/{quote_id}", response_model=QuoteResponse)
def get_quote(quote_id: int, session: Session = Depends(get_session)):
    quote = session.get(Quote, quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")
    return quote


# ── 4. PUT /quotes/{id}  →  Update a quote ──────────────────────
@app.put("/quotes/{quote_id}", response_model=QuoteResponse)
def update_quote(
    quote_id: int,
    data: QuoteCreate,
    session: Session = Depends(get_session),
):
    quote = session.get(Quote, quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(quote, field, value)

    session.add(quote)
    session.commit()
    session.refresh(quote)
    return quote


# ── 5. DELETE /quotes/{id}  →  Delete a quote ───────────────────
@app.delete("/quotes/{quote_id}", status_code=204)
def delete_quote(quote_id: int, session: Session = Depends(get_session)):
    quote = session.get(Quote, quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")
    session.delete(quote)
    session.commit()


# ── 6. POST /quotes/{id}/explain  →  AI explains the quote ──────
@app.post("/quotes/{quote_id}/explain", response_model=ExplainResponse)
def explain(quote_id: int, session: Session = Depends(get_session)):
    quote = session.get(Quote, quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")

    explanation = explain_quote(quote.quote_text, quote.author)
    return ExplainResponse(
        quote_id=quote.id,
        quote_text=quote.quote_text,
        explanation=explanation,
    )
# AI-BASED CUSTOMER SUPPORT TICKET CLASSSIFICATION SYSTEM:
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from dotenv import load_dotenv
load_dotenv()

llm = ChatGroq(
model="openai/gpt-oss-120b",
temperature = 0
)
ticket_classification = PromptTemplate(
    input_variables=["ticket"],
template = """
You are a customer support ticket classifier.

Classify the ticket into exactly ONE category.

Categories:

- Billing: payments, refunds, invoices, subscription charges.
- Technical issue: bugs, crashes, errors, app not working.
- Account Access: login problems, password reset, account locked, authentication issues.
- General inquiry: questions about features, profile settings, product information, or anything that does not fit the above categories.

Ticket:
{ticket}

Return only JSON.

{{
  "category": "<category>"
}}
"""
)
chain = ticket_classification|llm
tickets = [
     "I was charged twice for my subscription.",
    "The app crashes when I open it.",
    "I cannot log into my account.",
    "How do I update my profile?"
]
for ticket in  tickets:
    response = chain.invoke({"ticket":ticket})
    print("Ticket:")
    print(ticket)
    print("classification:")
    print(response.content)
