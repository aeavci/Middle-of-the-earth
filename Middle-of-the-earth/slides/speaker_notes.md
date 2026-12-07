# Speaker notes - LOTR Knowledge Graph presentation (10 minutes)

| Speaker | Slides | Time |
|---|---|---|
| Speaker 1 | 1-2 (intro), 9-10 (tests, conclusion) | about 3 min 20 s |
| Speaker 2 (best: whoever built the graph) | 3-5 (LPG, ontology, inference) | about 2 min 25 s |
| Speaker 3 (Arif, who built the chatbot) | 6-8 (chatbot, live demo) | about 3 min 50 s, with the live questions |

About 945 spoken words: roughly 7.3 minutes at a calm pace (130 words a minute). That leaves about 2 minutes for typing and waiting during the live demo, the handovers and the pause on slide 9. Text in [brackets] is a stage direction, not to be read out.

## Before the talk

- The assignment asks for 2-3 example questions and answers from the chatbot, live or as a recording. We ask three questions live on slides 7-8.
- About 15 minutes before: open the notebook in Colab (Secrets on), Runtime -> Run all. It runs the three example questions, which also wakes up Neo4j Aura and Gemini, then stops at the question box (section 4). Leave it there: an empty Enter would end the loop and start the 5-minute test suite. If the runtime has disconnected by the time you present, Run all again.
- If the Wi-Fi or Colab fails, stay on slides 7-8: they show the same questions from our test run. (Optional: a short screen recording of the live questions as an extra backup.)
- Live questions, in this order (each took 3-16 s in our test run): 'Who are Gimli's companions?', 'What is the relationship between Sam and Frodo?', 'Who killed Boromir?'. Avoid the Shire-to-Mordor path live: it took 140 s in the test run.
- Live answers can be worded differently from the slides: read out what appears.

## Slide 1 - One Rule to Link Them All

[Speaker 1 · about 25 s] Hi everyone, our topic is number 8, The Lord of the Rings. One question drove the whole project: our graph had all nine members of the Fellowship, so why couldn't it tell us who Gimli's companions are? We'll show how one rule linked them all, and a chatbot that answers from the graph and says whether each answer was stored or inferred.

## Slide 2 - LPG + Ontology + Inference = Knowledge Graph

[Speaker 1 · about 35 s] Here's the formula from the assignment, with our numbers. We wrote the LPG by hand: 18 nodes and 23 relationships from two Wikipedia articles. Then a small RDFS ontology of 47 triples, and one inference rule that added 36 relationships. On top, a GraphRAG chatbot, tested on 12 questions with three prompt versions. Now, the graph itself.

## Slide 3 - Task 1 · The LPG stores facts, not their meaning

[Speaker 2 · about 50 s] Task 1. Everything here comes from the text: the characters, the Fellowship, five places and the One Ring. Race is just a string property, like 'Hobbit'. This graph already answers a lot: who's in the Fellowship, who carries the Ring, the route from the Shire to Mordor. But ask 'Who are Gimli's companions?' and you get zero rows. Gimli and Legolas are both in the Fellowship, so of course they're companions, but no edge says so. That rule lives only in our heads, so neither the database nor an LLM reading the schema knows it.

## Slide 4 - Task 2 · An RDFS ontology gives the graph a vocabulary

[Speaker 2 · about 45 s] Task 2 starts with the ontology: 47 triples written with rdflib, with Hobbit, Man, Elf, Dwarf and Wizard as subclasses of Character, and a domain and range for five properties. We loaded it into Neo4j with rdflib-neo4j and linked each of the 18 nodes to its class with INSTANCE_OF. The domain/range check found zero violations. Zero could also mean a check that never fails, so we tested it: we moved the One Ring into the Shire with a LIVES_IN edge, and the check caught it.

## Slide 5 - Before / after · Gimli's companions: 0 → 8

[Speaker 2 · about 50 s] Now the rule: if two characters are members of the same group, they're companions. It created 36 COMPANION_OF relationships, one per pair of the nine members, each marked inferred: true, so they never get mixed up with facts from the text. Companionship goes both ways, so we store each pair once and query it without direction. The result: 'Who are Gimli's companions?' went from zero rows to eight. Next, the chatbot that asks this graph questions.

## Slide 6 - Task 3 · The GraphRAG chatbot

[Speaker 3 · about 1 min] Task 3, the chatbot. Gemini runs inside Colab, so we need no API key. It reads the graph schema and writes a Cypher query; we run it on Neo4j and send the rows back, and Gemini must answer from those rows only. Two parts we're proud of. Safety: anything that writes is rejected, every query runs read-only, and v3 refuses a relationship type the graph doesn't have. And provenance: our code, not the LLM, says whether an answer comes from explicit or inferred relationships, so it can't be made up. Prompt v1 is just the schema; v2 adds names, meanings, rules and examples; v3 fixes the errors we saw in v1 and v2.

## Slide 7 - Demo · explicit vs inferred answer

[Speaker 3 · about 1 min 30 s, with the live question] Let's ask it live. [Switch to the Colab tab: the notebook has already run and the question box is waiting.] First, the question the LPG couldn't answer: 'Who are Gimli's companions?' [Type it. While it runs:] Gemini should write a query that follows COMPANION_OF in both directions. [When the answer appears:] Eight names, labelled inferred, because those edges come from rule R1, not from the text. [Back to the slide.] On the left, an explicit case from our test run with prompt v3: the Shire to Mordor. One does not simply walk into Mordor, but four hops get you there, and each is a ROUTE_TO edge written in the text. This query returned only place names, so the provenance line can't name ROUTE_TO; the report discusses that limit.

## Slide 8 - Demo · mixed and out-of-graph questions

[Speaker 3 · about 1 min 20 s, with the live questions] Two more, live. [Type:] 'What is the relationship between Sam and Frodo?' [While it runs:] This one mixes both kinds of knowledge. [Answer:] Sam is Frodo's gardener, written in the text, and his companion, inferred by the rule, so explicit plus inferred. Now a trap: [type] 'Who killed Boromir?' Every Tolkien fan knows, and so does Gemini, but it's not in our graph. [Answer:] The bot says the graph doesn't contain it instead of answering from memory. That's grounding. [If asked how: in our test run with prompt v3, gemini saw that nothing in the schema is about deaths and answered NONE instead of writing a query.]

[If Colab is slow or offline, stay on slides 7 and 8: they show these questions from our test run.]

Handover: 'So how did the tests go?'

## Slide 9 - Tests · 12 questions, 7 types, prompts v1, v2, v3

[Speaker 1 · about 1 min 40 s] How did the tests go? We wrote 12 questions of 7 types, each with a hand-written reference query, and judged every answer ourselves. Here's one answer from prompt v1: 'Frodo has more companions than Gandalf.' Valid Cypher, real data. Can anyone spot the problem? (pause) Both have eight. The query kept only the top row with LIMIT 1, so the tie vanished, and v1 did it in both runs. That's the most dangerous kind of error, because it looks perfectly grounded. We ran v1 and v2 twice, and the number of correct answers moved: v1 9, then 10; v2 10, then 9. All 59 final queries were valid and read-only. The other slips: for Q11 Gemini used the race property instead of the ontology, and for Q1 it gave Aragorn's details but not his links. So we wrote v3, one fix per slip, and it got 12 of 12: it reported the tie, used the class hierarchy, and for Boromir answered NONE. One caveat: we wrote v3 knowing these questions, so new questions would be the fair test. [If asked about provenance 59/60: the one miss is the v2 repeat of Q12. It matched any relationship into Boromir and found only Aragorn's COMPANION_OF edge, so the label said inferred instead of none; the answer itself still said 'not in the graph'.] The full tables are in the report appendix.

## Slide 10 - Limitations and conclusion

[Speaker 1 · about 40 s] To wrap up, three limits. Our rule ignores time: Boromir tries to take the Ring and dies, yet stays everyone's companion forever. RDFS can't even say that companionship is symmetric, so we used domain and range as checks. And listing every name in the prompt works for 18 nodes, not thousands. Our takeaway: the LPG had the facts; the ontology and the rule put the meaning into the graph, and the prompt puts it in front of the LLM. That's what gives grounded answers with provenance. Thank you; we're happy to take questions.

## Q&A prep

- **Why provenance 59/60?** The v2 repeat of Q12 matched any relationship into Boromir and found only Aragorn's COMPANION_OF edge, so the label said inferred instead of none. The answer itself still said the graph does not contain the information.
- **Why does the Q5 answer of v3 not name ROUTE_TO?** Its query returned place names only, so the code could not see which relationships the path used. Provenance is only as precise as what the query returns.
- **Prompt v3's Example 2 still filters on race: 'Hobbit'.** True: we kept the prompt exactly as it ran (report Appendix A4). Its rule says to use INSTANCE_OF, and Gemini followed the rule on Q8, Q9 and Q11.
- **Is 12/12 for v3 a fair score?** No: v3 was written after seeing the v1/v2 errors on these 12 questions. It shows that the fixes work, not that v3 generalizes; new questions would be the test.
- **Why store COMPANION_OF once per pair?** Neo4j relationships always have a direction. Storing both directions would double every companion count; we store a.name < b.name and query without direction.
- **Why use domain/range as checks?** In RDFS they are inference rules (they would derive the class of the subject). We used them as a closed-world check, which is closer to SHACL.
- **Backup live questions:** 'Did any companion of Frodo try to take the One Ring?' (Boromir: inferred COMPANION_OF plus explicit TRIED_TO_TAKE). 'Who destroyed the One Ring?' (Gollum is not in the graph, so the bot should say it does not know).
