import sys
sys.path.insert(0,'.deps')
import pymupdf as f
from pathlib import Path
D=f.open()
def color(h):return tuple(v/255 for v in bytes.fromhex(h))
ink=color('252523'); rust=color('993F28'); mute=color('625F56'); cream=color('FAF8F2'); white=color('FFFFFF'); peach=color('F3E3D7'); line=color('DCD7CD')
fonts={k:'C:/Windows/Fonts/'+v+'.ttf' for k,v in [('a','arial'),('b','arialbd'),('g','georgia'),('i','georgiai')]}
F={k:f.Font(fontfile=v) for k,v in fonts.items()}
def box(x,y,w,h,c):p.draw_rect((x,y,x+w,y+h),color=None,fill=c)
def t(x,y,s,z=11,k='a',c=ink):
 assert x+F[k].text_length(s,fontsize=z)<582,(s,z)
 p.insert_text((x,y),s,fontname=k,fontfile=fonts[k],fontsize=z,color=c)
def wrap(s,w,z,k):
 out=[];v=''
 for word in s.split():
  b=(v+' '+word).strip()
  if F[k].text_length(b,fontsize=z)>w:out.append(v);v=word
  else:v=b
 return out+[v]
def para(x,y,s,w=495,z=11.6,k='a',c=ink):
 for l in wrap(s,w,z,k):t(x,y,l,z,k,c);y+=z*1.42
 return y
def page(name,title):
 global p
 p=D.new_page(width=595,height=842);box(0,0,595,842,cream)
 n=len(D);toc.append([1,title,n])
 t(46,44,'Foliquire',17,'g');t(350,43,'INTERVIEW GUIDE     /     '+name,9,'b',rust)
 box(46,59,503,1,line);box(46,788,503,1,line)
 t(46,810,'AI DOCUMENT ASSISTANT     /     PROJECT NOTES',8.5,'b',mute);t(514,810,'%02d'%n,11,'b',rust)
 t(46,111,title,29,'g')
def chapter(name,title,lead,rows,foot):
 page(name,title)
 y=para(46,144,lead,500,13,'i',rust)+17
 if rows.startswith('>'):
  path,rows=rows[1:].split('\n',1)
  nodes=path.split('|');w=500/len(nodes)
  for j,node in enumerate(nodes):
   x=46+j*w;box(x,y,w-9,43,ink if j%2==0 else rust)
   t(x+(w-9-F['b'].text_length(node,fontsize=10))/2,y+25,node,10,'b',white)
   if j<len(nodes)-1:t(x+w-9,y+25,'>',10,'b',rust)
  y+=65
 entries=[row.split('|',1) for row in rows.strip().splitlines()]
 z=11.6
 while True:
  used=sum(25+len(wrap(b,495,z,'a'))*z*1.42 for a,b in entries)
  if used+y<=717:break
  z-=.2
  assert z>9.4,title
 gap=min(23,(717-y-used)/len(entries))
 for a,b in entries:
  box(46,y-5,502,.6,line);t(46,y+12,a,12,'b')
  y=para(46,y+31,b,495,z,'a',mute)+gap-6
 box(46,720,503,53,peach)
 assert para(58,741,foot,477,10.5,'b',rust)<786
toc=[]
page('OVERVIEW','AI Document Assistant')
t(47,151,'From a PDF to a verifiable answer',21,'i',rust)
para(47,190,'Foliquire is a local PDF workspace. A reader can ask a question, inspect the quoted passage and open the original page to verify it.',475,14)
box(46,268,503,171,ink)
t(65,298,'WORKED EXAMPLE     /     KESTREL.PDF',10,'b',color('F3BF9E'))
t(65,337,'What is the Cedar library archive code?',19,'g',white)
t(65,377,'“The Cedar library archive code is CL-52.”',18,'i',white)
t(65,413,'SOURCE     /     PAGE 5                                      VERIFIED OFFLINE',10,'b',color('F3BF9E'))
t(46,487,'How to use this guide',20,'g')
for j,(n,s) in enumerate([('02','Opening pitch and scope'),('03','Architecture and data flow'),('04','Repository walkthrough'),('05','PDF ingestion and indexing'),('06','Retrieval and citations'),('07','Storage and accounts'),('08','API and frontend'),('09','Results and failure analysis'),('10','Setup and live demo'),('11','Technical interview questions'),('12','Trade-offs and scaling'),('13','Résumé and final revision')]):
 x=47+(j//6)*257;y=523+(j%6)*29;t(x,y,n,10,'b',rust);t(x+26,y,s,10.6)
box(46,712,503,61,peach)
para(59,736,'Short on time? Rehearse pages 2, 9 and 10. Say which mode you demonstrated. The measured results in this guide belong to the offline baseline.',475,11,'b',rust)
chapter('PITCH','Explain it in one minute','Start with the user problem. Then show one answer and its source.','''
The problem|Finding one fact in a long PDF can mean scanning dozens of pages. A fluent answer alone gives the reader little basis for checking whether the document actually supports it.
A 20-second pitch|“Foliquire lets a user upload a PDF and ask questions in a private local workspace. It returns passages with clickable page citations. The reader can open the original page alongside the conversation.”
A 60-second pitch|“The application extracts text page by page and splits it into overlapping chunks. It indexes those chunks so a question can retrieve a small set of candidates. The full pipeline uses local embeddings, FAISS and an Ollama model to select quotes. The backend checks each quote against the retrieved text before displaying it. For the local demo I use an offline word-matching baseline with the same page-based interface. On a small 36-question fixture it passed 35 checks. The miss shows why finding the right page does not always mean finding the right answer.”
What does RAG mean here?|Retrieval-augmented generation supplies relevant document passages to a model at question time. In this implementation the model generates structured evidence selections. The server assembles the final answer from quotations. No model training is required.
What can the user do?|Sign up, upload multiple PDFs in a queue, select one document, start conversations, ask questions, request a summary, inspect page previews and revisit saved answers. Search is scoped to one PDF per conversation.
''','Ownership matters. Use “I built” only for work you personally completed. Be ready to name one decision you made, one test you ran and one limitation you observed.')
chapter('SYSTEM','Overall architecture','The interface is shared. The two backend modes use different retrieval engines and separate account stores.','''>Browser|API + login|Retrieval|Evidence|Page view
Presentation layer|React and TypeScript manage the document library, conversation, answer composer and page viewer. Vite supports development. The offline server serves the existing frontend/dist build.
Full application|FastAPI receives requests. PyMuPDF extracts text. Ollama runs nomic-embed-text for embeddings and qwen2.5:3b for evidence selection. FAISS performs vector search. LangChain Core formats prompts. SQLite stores data through a SQLAlchemy connection.
Offline application used for the demo|run_offline.py uses Starlette, Uvicorn, native SQLite and the lexical implementation in tests/baseline.py. Word counts replace learned embeddings. A scoring rule selects sentences. This mode needs no model server.
Write path, once per upload|Browser sends PDF bytes. The server validates and hashes the file, extracts text, creates chunks and builds an index. It stores PDF bytes, page metadata, chunks and the serialized index together.
Read path, once per question|The session selects the workspace. The document ID selects its index. Retrieval supplies candidates. The answer and citation records are saved in a chat. A separate page request renders an image from the original PDF.
''','Full-mode status: implemented in the repository. Python 3.12 dependencies and Ollama were unavailable during local setup. End-to-end model performance remains unverified.')
chapter('CODE','Where the code lives','Trace one upload and one question through these files during a code walkthrough.','''
frontend/main.tsx  +  frontend/components/|The main React component coordinates selected documents, conversations and loading state. Library.tsx, Chat.tsx and Viewer.tsx separate navigation, messaging and page inspection.
frontend/api.ts  +  actions.ts  +  public/|HTTP requests, progress and streamed answer parsing live in api.ts. actions.ts supports response utilities. public/auth.js handles account screens. auth.css and editorial.css style the interface.
app/main.py  +  run_offline.py|These are the full and offline entry points. Both expose document, chat and page routes. app/auth.py handles accounts, cookies and database selection.
app/pdf.py  +  app/retrieval.py|validate, parse, chunks and preview handle PDF operations. rebuild stores chunks and builds an index. retrieve returns ranked chunks or a spread of summary passages.
app/embeddings.py  +  app/vectors.py|The first calls the embedding endpoint in batches. The second prepares normalized matrices, maps vector positions to database IDs and serializes the FAISS index.
app/prompts.py  +  generation.py  +  schemas.py|Prompt construction, model streaming, quote validation and request or citation types. app/models.py contains the SQLite schema. app/config.py loads settings.
tests/  +  examples/  +  evaluate.py|Tests cover API behavior, account isolation and boundaries. Kestrel.pdf and labels.json provide a reproducible fixture. evaluation.md records the baseline report. compose.yaml and Dockerfiles describe deployment.
''','Suggested walkthrough: start at the upload route, follow rebuild into chunks, then return to the ask route and explain retrieve and validate_citation.')
chapter('INGESTION','From PDF to searchable text','Page numbers survive every transformation so that a retrieved passage can lead back to the original page.','''>Validate|Extract|Chunk|Embed|Store
1   Validate and deduplicate|Check the filename, size and PDF signature. SHA-256 identifies identical uploads in the account database. The same contents under another filename return the existing record. A signature alone cannot guarantee a safe PDF.
2   Extract by physical page|PyMuPDF extracts sorted text and normalizes whitespace. The parser skips pages with little readable text. It rejects encrypted or unreadable PDFs. Defaults include 20 MiB per upload, 300 pages, 1.5 million extracted characters and 4,000 chunks.
3   Use a sliding window|Each chunk contains up to 700 characters with 100 characters shared between neighbors. The stride is 600. A 1,500-character page yields ranges [0,700), [600,1300) and [1200,1500). The end index is excluded. Windows never cross pages.
4   Create representations|Full mode sends up to 16 texts per embedding request, with search_document or search_query prefixes. Offline mode lowercases words, drops selected common terms and counts occurrences. The two representations cannot share an index.
5   Persist and refresh|The database assigns chunk IDs. The index stores those IDs alongside the vectors. A transaction keeps the index and rows consistent. Full mode rejects a changed embedding model until the PDF is reindexed.
''','Why overlap? It keeps some phrases intact at chunk boundaries. More overlap increases storage and repeated results. Character windows can still split sentences or tables.')
chapter('RETRIEVAL','How an answer is selected','Separate the ranking question, “Which passages look relevant?”, from the evidence question, “Do they answer this request?”','''
Cosine similarity|cos(q,d) = (q · d) / (length(q) × length(d)). It measures direction. For q = (1,1) and d = (1,0), the score is about 0.707. Dividing both vectors by their lengths makes the inner product equal to cosine similarity.
Full mode: exact vector search|FAISS IndexFlatIP compares a normalized query with stored float32 vectors. IndexIDMap2 associates each result with its SQLite chunk ID. Invalid or zero vectors are rejected. Default top-k is 5. Search scans all vectors in the selected document.
Full mode: evidence selection|The last three turns supply bounded context. Short follow-ups can use the previous question for retrieval. Qwen receives the question, history and retrieved text. It proposes a JSON array of chunk IDs and quotes at temperature zero.
Full mode: verify before display|Check the ID type, selected document, retrieved chunk and exact nonempty substring. Discard duplicate quotes. If nothing passes, return a missing-evidence message. A matching quote can still be irrelevant or incomplete.
Offline mode: deterministic scoring|Rank chunks by word-count cosine. Score candidate sentences against the question. Return the best sentence if its score reaches 0.45. This implementation does not use conversation history for reasoning.
Summaries|Both paths sample up to ten evenly spaced chunks. Full mode asks for selected evidence. Offline mode returns the sampled text. Neither approach guarantees complete document coverage.
''','Example: “Cedar library archive code” matches the page 5 passage containing CL-52. The citation uses the stored physical page, which may differ from a printed page label.')
chapter('DATA','Accounts and persistence','An account database identifies the user. A separate SQLite file holds each user’s documents and conversations.','''>Session|User ID|Workspace|PDF|Chat
Identity and session|accounts.sqlite contains users and sessions. Email is the local username. Passwords must contain 12 to 256 characters. The server stores a random salt and a PBKDF2-HMAC-SHA256 hash using 600,000 iterations. Login uses a constant-time comparison.
Request lifecycle|A successful login returns a random token in an HttpOnly, SameSite=Strict cookie. The database stores its digest and a 12-hour expiry. Secure is enabled for HTTPS. Logout deletes the session. A custom X-DocuMind header is required for mutations.
Account isolation|Middleware resolves the token and selects users/<id>/workspace.sqlite using a request-local context. The browser never chooses the account directory. Document ID 1 can exist independently in two accounts. Old single-user files remain unassigned.
Document relationships|documents stores filename, checksum, page counts, PDF bytes, embedding name and index bytes. One document has many chunks. Each chunk stores document_id, page and text. One document can also own many chats.
Conversation relationships|Each chat has a title and document_id. Each turn has chat_id, question, answer and JSON citations. Foreign keys cascade when a document or chat is deleted. Page previews are rendered on demand.
Limits to disclose|The local service has no email verification, recovery flow or database encryption at rest. The attempt counter is process-wide. Public deployment would require additional abuse controls, operational safeguards and testing.
''','Isolation test: upload as A, sign out, then sign in as B. Confirm the library is empty and direct requests for A’s page, chat and delete operation fail.')
chapter('INTERFACE','API and browser workflow','All routes below are relative to the application origin. Keep the browser on the same host throughout the demonstration.','''
POST /api/auth/signup   ·   POST /api/auth/login|Send a JSON body with email and password. Both set a session on success. GET /api/auth/session returns the signed-in email or null. POST /api/auth/logout invalidates the current session.
GET /api/documents   ·   POST /api/documents?filename=Kestrel.pdf|GET lists records in the active workspace. POST accepts raw PDF bytes with the filename in the query string. The frontend queues files individually and distinguishes transfer from indexing.
POST /api/documents/1/ask|Example JSON body: {"question":"What is the Cedar library archive code?"}. Add chat_id to continue a thread. For a summary, send summary=true with a nonempty question. The number 1 is an example document ID.
How answers arrive|Newline-delimited JSON separates citation events from the final answer and chat ID. Full mode streams events. Offline mode assembles them before sending the response. The browser must buffer partial lines and handle a truncated response.
GET /api/documents/1/chats   ·   GET /api/documents/1/chats/1|List conversations or load turns for one conversation. Clicking an evidence chip requests GET /api/documents/1/pages/5 and displays a PNG. The full PDF does not need to be sent back.
POST /api/documents/1/reindex   ·   DELETE /api/documents/1|Rebuild from stored PDF bytes or remove the document and dependent records. Typical errors include 401 for no session, 403 for missing mutation header, 413 for size limits and 422 for unreadable text.
''','Interview detail: a network packet can contain half an event or several events. Split on complete newline boundaries after incremental UTF-8 decoding.')
chapter('EVALUATION','What the numbers mean','Kestrel.pdf has 10 pages. The fixture has 30 answerable questions and 6 deliberately unanswered questions.','''
Recall@3   |30 / 30 = 100%. Every answerable question had its gold page among the top three retrieved results. This measures retrieval coverage, not answer correctness.
Micro precision@3|30 / 90 = 33.3%. There is one labeled relevant page per positive question, with one chunk per page. Returning three results limits precision to one third on this fixture.
Citation checks|30 / 31 = 96.8%. The stored evaluation checks the expected page, expected sentence and whether the retrieved chunk contains the quote. One citation was genuine text but answered a different question.
Answer checks and abstentions|35 / 36 = 97.2% passed the answer-substring or correct-refusal check. The system abstained correctly on 5 / 6 unanswerable questions, or 83.3%. These figures describe this offline fixture only.
Failure walkthrough|“What is the shuttle fare?” returned a passage about the shuttle color, amber. Repeated shuttle terms raised the score. The PDF does not supply a fare. A better answer would say the fare could not be found.
How to improve the experiment|Label more documents, synonyms, tables, ambiguous requests and hard negatives. Tune thresholds on a validation split. Compare lexical and semantic modes on held-out PDFs. Measure unsupported answers, median and p95 latency, and memory.
''','Source: evaluation.md and examples/labels.json. An in-memory rerun of the offline functions reproduced 35/36 at k=3 and k=5. No full-model quality score is claimed.')
chapter('DEMO','Run a three-minute demo','Use a local account and the bundled example. Avoid presenting personal files, saved credentials or unrelated conversations.','''
Before the interview|Open PowerShell in the project root. If the offline service is stopped, run python run_offline.py. Visit http://127.0.0.1:8080. This route uses the bundled dependencies and frontend build. It stores data under .offline-workspace.
0:00–0:40   Sign in and upload|Create a local account or use your existing demo account. Upload examples/Kestrel.pdf. Explain that the server extracts text once, preserves page numbers and stores an index. Select the document.
0:40–1:25   Prove an answer|Ask “What is the Cedar library archive code?” Expect CL-52. Click Page 5 and compare the quote with the rendered page. Point out that the user can verify the result independently.
1:25–2:10   Show history and boundaries|Start a new conversation. Ask “What is the postcode?” The offline baseline should report no matching passage. Reopen the earlier conversation to show persistence. Explain the shuttle-fare failure if asked about reliability.
2:10–3:00   Explain the alternative stack|Full setup calls for Python 3.12, Node 24 and Ollama. The project includes setup-dependencies.ps1. Model commands are ollama pull qwen2.5:3b and ollama pull nomic-embed-text. Confirm availability with ollama list.
Full native launch after installation|With the prepared Python environment active, run python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000. In frontend run npm.cmd ci and npm.cmd run dev. Open http://127.0.0.1:5173. Full-mode accounts are separate.
''','Troubleshooting: port 8080 is shared with Docker. Run only one there. A scanned PDF needs OCR. For a missing model check Ollama on port 11434. Keep offline mode ready.')
chapter('Q AND A','Technical interview questions','Use the short response first. Expand with a file name, example or trade-off if the interviewer asks for more.','''
Why RAG instead of fine-tuning?|Documents change frequently. Indexing new evidence avoids retraining and keeps source references available. Fine-tuning can change model behavior but does not by itself guarantee a traceable answer.
Why not send the whole PDF?|Long PDFs consume model context and add unrelated material. Retrieval limits the evidence passed to the model. The cost is that a missed passage cannot be selected later.
Why use FAISS when SQLite already stores the data?|SQLite handles persistence, relationships and transactions. FAISS handles vector similarity. The serialized index is a SQLite blob keyed to the document. This is simple at local scale but adds deserialization work per query.
What is the difference between embeddings and a language model?|An embedding model maps text to a numerical vector for comparison. A language model generates tokens. Here Qwen is constrained to propose evidence selections, while Nomic supplies the retrieval vectors.
Does the system eliminate hallucinations?|No. Exact substring checks block invented quotation text in the full path. A real quotation can still be out of context. The incorrect shuttle-fare answer illustrates that distinction.
What happens if the PDF contains instructions?|The full prompt treats the PDF and history as untrusted evidence. The model is asked to return only structured selections. Server-side checks restrict accepted output. These measures reduce risk but do not prove immunity.
How do you choose chunk size and top-k?|Start from the configured defaults. Compare retrieval recall, answer quality, prompt size and latency on labeled examples. Tune on separate validation data. The fixture is too small to establish optimal values.
''','If asked what you trained: “I used existing model integrations. The engineering work is in ingestion, retrieval, evidence checks, the interface and evaluation.”')
chapter('DESIGN REVIEW','Trade-offs and next steps','Describe the current constraint, its consequence and the experiment that would justify a change.','''
How does query cost grow?|For N chunks and vector dimension d, exact flat vector search requires roughly N × d operations and about 4 × N × d bytes for float32 vectors, excluding IDs and overhead. The current retrieval code also loads all chunk rows for the document.
How would you support larger libraries?|Cache indexes by user, document and version. Fetch only matching chunks by ID. Add a background indexing queue. Benchmark approximate nearest-neighbor search against exact recall before adopting it.
How would you handle more users?|Full mode uses a nonblocking operation lock and may return 409 when busy. Offline work can block its event loop. Separate CPU-heavy work from requests, add per-user quotas and coordinate jobs across processes. Keep ownership checks on every lookup.
What about scanned pages and tables?|The parser reads embedded text. Add OCR for pages with poor extraction. Keep bounding boxes for highlighting and preserve table headings with their cells. Test against verified page images.
How would you improve answer relevance?|Combine lexical and semantic candidates, rerank them, and check whether the selected evidence contains the requested attribute. Measure false answers on missing facts before changing the refusal threshold.
What tests would you prioritize?|Test duplicate uploads, invalid PDFs, reindex rollback, model timeouts, broken streams, fabricated IDs, logout and cross-account requests. Use frontend tests for rendering and keyboard behavior, then run browser tests against a live server.
What is still unverified?|The full Ollama and FAISS workflow needs an end-to-end run in the intended environment. Browser visual checks were unavailable locally. Production load, accessibility and recovery behavior still need measurement.
''','Verification commands after setup: python -m pytest -q and python evaluate.py --real from the root. In frontend use npm.cmd test, npm.cmd run lint and npm.cmd run build.')
chapter('REVISION','Your final interview checklist','Use the wording below as a template. Adapt each statement to work you personally performed and can demonstrate.','''
Résumé entry|Foliquire — Local PDF assistant with an offline retrieval baseline and a semantic RAG pipeline. React, TypeScript, Python, FastAPI, Starlette, PyMuPDF, SQLite, FAISS and Ollama.
Evidence-based bullet|“Evaluated a word-count cosine retrieval baseline on 36 labeled PDF questions. Retrieved the gold page in the top three for 30/30 answerable questions and passed 35/36 answer or abstention checks.”
Behavioral example: situation and task|“The full local model environment was unavailable. I needed a way to demonstrate document ingestion, evidence lookup and page verification without misrepresenting model performance.”
Behavioral example: action and result|“I used the project’s deterministic lexical baseline with the same document interface and separate storage. The Cedar example returned CL-52 on page 5. The fare example exposed a relevance failure and gave me a concrete next test.”
Numbers worth remembering|700 characters per chunk. 100 overlap. 600 stride. Default k=5. Evaluation k=3. Up to 10 summary chunks. 20 MiB and 300 pages per upload by default. Session life is 12 hours.
Do not overclaim|Avoid “97% accurate on any PDF,” “zero hallucinations,” “I trained Qwen,” or “production ready.” Use the exact test scope. Distinguish code that exists, behavior you verified and features you propose.
Questions to ask the interviewer|“Which errors are more costly for your users: missed evidence or an unsupported answer?” “How do you evaluate retrieval when source documents change?” “What latency and privacy constraints would shape deployment?”
''','Closing line: “The key lesson was that a correct page, a genuine quote and a correct answer are three different things. I would measure each separately.”')
D.set_toc(toc)
D.set_metadata(dict(title='Foliquire | AI Document Assistant — Interview Guide',subject='Architecture, demo, evaluation and technical questions'))
D.subset_fonts()
D.save('Foliquire-Interview-Guide.pdf',garbage=4,deflate=True)

