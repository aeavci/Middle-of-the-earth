# Speaker notes: final presentation

About 10 minutes with the live demo. Text in [brackets] is not read out. The same notes are in the PowerPoint file.

## 1. One Rule to Link Them All

[Part A speaker · 15 s] Hello, we're Mirza, Adam and Arif. In Assignment 4 we built a small knowledge graph of the Fellowship of the Ring. For the final project we scaled it up to the whole story and connected it to Wikidata.

## 2. Same architecture, seven times the relationships

[Part A speaker · 30 s] We expanded the Assignment 4 pipeline with more systematic evaluation and performance. What changed is the size. We went from 32 to 145 nodes and from 92 to 637 relationships, and from one inference rule to three. That is 4.5 times as many nodes and nearly seven times as many relationships, enriched with Wikidata facts.

## 3. The story graph: 83 nodes, 181 hand-written facts

[Part A speaker · 35 s] This is the part we wrote by hand with CREATE statements. It now covers the whole story: 34 characters, 27 places, the groups, the artifacts, and events such as the Battle of the Pelennor Fields. Aragorn and Frodo are the best connected. With the events in the graph we can ask who fought where, and with a 12-step route from the Shire to Mount Doom we can ask real path questions.

## 4. The ontology: 18 classes on three levels

[Part A speaker · 35 s] The ontology is still RDFS in a Turtle file. It has 18 classes on up to three levels, for example Agent, Character, Elf, and a domain and a range for each of the 39 properties. Every story node is linked to its most specific class, so Legolas is an instance of Elf. The chatbot uses this for questions like 'Which characters are Elves?'. All 301 edges covered by the ontology now pass. Our first import treated the Phial as a weapon. The revised mapping records that Sam possessed it and preserves the original Wikidata property P520.

## 5. Chained rules find facts nobody wrote down

[Part A speaker · 50 s] We have three rules. R1: members of the same group are companions. R2: being located in a place is transitive. R3 is chained on R2: if you took part in an event, you were at its place, and in every place that contains it. For example, we wrote that Éowyn fought at the Pelennor Fields, and that this battle took place in Minas Tirith. R2 says that Minas Tirith is within Gondor. So R3 concludes that Éowyn was in Gondor, which nobody wrote. Together the rules add 109 relationships, all marked inferred: true.

[If asked: 18 of the 27 WITHIN relationships repeat a direct LOCATED_IN step; 9 are new, longer ones.]

## 6. Wikidata: 81 of 83 nodes linked

[Part B speaker · 60 s] Next, we connected the graph to Wikidata. We searched a Wikidata item for every story node, and found one for 81 of the 83. With SPARQL we then fetched descriptions, aliases and relationships. Every linked node has a type and a narrative universe, including the Undying Lands. We mapped 80 Wikidata statements to 63 existing relationships. We added 172 new edges, including 135 work appearances for characters, places, artifacts, groups and events. The hard part was names. A search for Balrog finds the species, but our Balrog is one individual, Durin's Bane. The Scouring of the Shire is only a chapter in Wikidata, not an event, so we left it unlinked.

[If asked: 4 facts were rejected by our domain and range check, e.g. Bag End 'owned by' Bilbo, because Bag End is a place and not an artifact.]

## 7. The chatbot now picks its schema before it asks

[Part C speaker · 40 s] The chatbot keeps the Text2Cypher architecture. New is the second step: before the LLM writes a query, our code looks at the question and keeps only the part of the schema it needs. Then Gemini writes the Cypher, we run it read-only, and Gemini writes the answer from the rows only. Finally our code, not the LLM, adds where the facts come from. If a query fails or finds nothing, the chatbot tries once more with the full schema.

## 8. Every answer names its source

[Part C speaker · 2 min, with the live demo] The graph has three kinds of facts, and the chatbot tells them apart. Let's ask it live. [Switch to Colab, section 8.]

1. 'Which route leads from the Shire to Lothlórien?' A path of five steps, all written by us, so: explicit.
2. 'Was Éowyn ever in Gondor?' This is the rule from before, so: inferred.
3. 'Which characters of the graph also appear in The Hobbit, according to Wikidata?' Only Wikidata knows this, and the answer says so.

[If Colab or the Wi-Fi fails, stay on this slide: these are the answers of our test run. Before the talk: check that the Aura database is running and run the notebook once.]

## 9. 16 of 16 test questions answered correctly

[Part C speaker · 35 s] We wrote 16 questions with gold answers: three for each of the five types and one that only Wikidata can answer. The chatbot answered all 16 correctly and included the expected source in all 16. But please read this number with care. We wrote the prompt knowing these questions, and each question was asked once. When we asked them again for the schema comparison, we did find an error. That's the next slide.

## 10. A character filter left out the Rohirrim

[Part C speaker · 45 s] The question was 'Who fought in the Battle of Helm's Deep?'. With the full schema, Gemini got it wrong in two of three runs. It searched for characters only, but the Rohirrim are a group, so they are missing from the answer. This kind of error is dangerous because nothing fails: the query is valid, it returns rows, and the answer repeats them faithfully. With the pruned schema it was right three times out of three. We added a check for simple questions asking who fought in a battle. When we replayed both failed queries, each returned the Rohirrim as well as the three people.

## 11. Indexes cut Aura database hits by 62%

[Part B speaker · 45 s] The six indexes cover name lookups on story and work nodes. The chart shows the Aura benchmark. In a separate local check after the Wikidata changes, EXPLAIN and PROFILE agreed on the starting operators for each query. Fourteen queries switched to index seeks. Total database hits fell from 1,259 to 535 locally. Q12 and Q13 do not filter on a name. Q16b is a separate control.

## 12. Schema pruning halves the tokens per question

[Part C speaker · 50 s] Part two: schema pruning. We ran every question three times with the full schema and three times with the pruned one, 96 runs in total. The schema shrinks by 89%, and all the tokens of a question by 50%. A typical question is also about 25% faster. We use the median here because Gemini's speed varies a lot and a few very slow calls would make pruning look better than it is. And quality did not suffer: 48 of 48 runs were right, against 46 of 48 with the full schema.

[If asked: tokens are estimated with tiktoken because Colab doesn't report them. The averages are 20.7 s and 13.0 s. We removed the waiting time of 4 runs in which Gemini gave no reply. 4 of the 16 queries were not written faster.]

## 13. What we learned

[Any speaker · 40 s] Of the 43 inferred locations, 23 depend on the place hierarchy. The answers included the expected sources in all 16 cases. A smaller schema also reduced token use. We knew the questions beforehand, so we need a new test set to see how well the results generalize. Thank you. We are happy to take questions.
