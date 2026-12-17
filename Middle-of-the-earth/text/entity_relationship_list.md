# Entity / relationship list

Extracted from `source_texts.md`. Source tags:
[F] = *The Fellowship of the Ring*, [C] = *Company of the Ring*, [T] = *The Two Towers*, [R] = *The Return of the King*, [A] = *Aragorn*.

Nodes: 83 (18 from Assignment 4, 65 new). Relationships: 23 from Assignment 4; the final project extension is still to be added.

## Labels and properties

| Label | Nodes | Properties |
|---|---|---|
| Character | 34 | name, race, alias, title |
| Group | 9 | name, size, alias |
| Place | 27 | name, type, category |
| Artifact | 7 | name, type, alias, category |
| Event | 6 | name, type, category |

`race` (Character) and `category` (Place, Artifact, Event) are plain properties in the LPG. They only become classes in the ontology: Hobbit, Man, Elf, Dwarf, Wizard, Ent under Character; Realm, Settlement, Stronghold, NaturalPlace under Place; Weapon under Artifact; Battle under Event. A node without a value (-) is an instance of the top class.

† = not stated word for word in the texts, only implied by them or general knowledge of the books.

## Nodes

### Character (34)

| # | name | race | other properties | source | new |
|---|---|---|---|---|---|
| 1 | Frodo Baggins | Hobbit | - | F, C, T, R, A |  |
| 2 | Samwise Gamgee | Hobbit | - | F, C, T, R, A |  |
| 3 | Merry Brandybuck | Hobbit | - | F, C, T, R, A |  |
| 4 | Pippin Took | Hobbit | - | F, C, T, R, A |  |
| 5 | Bilbo Baggins | Hobbit | - | F, R, A |  |
| 6 | Gandalf | Wizard | - | F, C, T, R, A |  |
| 7 | Aragorn | Man | alias: Strider, title: King of Arnor and Gondor | F, C, T, R, A |  |
| 8 | Boromir | Man | - | F, C, T |  |
| 9 | Legolas | Elf | - | F, C, T, R, A |  |
| 10 | Gimli | Dwarf | - | F, C, T, R, A |  |
| 11 | Sauron | - | title: Dark Lord | F, C, T, R, A |  |
| 12 | Elrond | Elf † | - | F, C, R, A | yes |
| 13 | Arwen | Elf | - | R, A | yes |
| 14 | Galadriel | Elf † | title: Lady | F, R, A | yes |
| 15 | Celeborn | Elf † | - | F, R | yes |
| 16 | Glorfindel | Elf | - | F | yes |
| 17 | Saruman | Wizard | alias: Sharkey | F, T, R, A | yes |
| 18 | Gollum | - | alias: Sméagol | F, T, R, A | yes |
| 19 | Théoden | Man † | title: King of Rohan | T, R, A | yes |
| 20 | Éomer | Man † | title: King of Rohan (after Théoden) | T, R | yes |
| 21 | Éowyn | Man † | - | R | yes |
| 22 | Faramir | Man † | title: Steward of Gondor and Prince of Ithilien | T, R, A | yes |
| 23 | Denethor | Man † | title: Steward of Gondor | R, A | yes |
| 24 | Gríma Wormtongue | - | - | T, R | yes |
| 25 | Isildur | Man † | title: King of Arnor and Gondor | F, A | yes |
| 26 | Elendil | Man † | - | A | yes |
| 27 | Arathorn II | Man † | - | A | yes |
| 28 | Gilraen | Man † | - | A | yes |
| 29 | Eldarion | - | - | A | yes |
| 30 | Rosie Cotton | Hobbit † | - | R | yes |
| 31 | Treebeard | Ent | - | T, R | yes |
| 32 | Shelob | - | title: great spider | T | yes |
| 33 | Balrog | - | title: ancient fire demon | F, C, T, A | yes |
| 34 | Lord of the Nazgûl | Man | - | R | yes |

### Group (9)

| # | name | other properties | source | new |
|---|---|---|---|---|
| 1 | Fellowship of the Ring | size: 9, alias: Nine Walkers | F, C, T, A |  |
| 2 | Nazgûl | size: 9, alias: Black Riders | F, C, R, A | yes |
| 3 | Rohirrim | alias: Riders of Rohan | T, R, A | yes |
| 4 | Ents | - | T, A | yes |
| 5 | Uruk-hai | - | T | yes |
| 6 | Rangers of the North | alias: Dúnedain | R, A | yes |
| 7 | Three Hunters | size: 3 | A | yes |
| 8 | Dead Men of Dunharrow | alias: Army of the Dead | R, A | yes |
| 9 | Corsairs of Umbar | - | R, A | yes |

### Place (27)

| # | name | category | other properties | source | new |
|---|---|---|---|---|---|
| 1 | The Shire | Realm | type: region | F, R, A |  |
| 2 | Rivendell | Settlement | type: Elven sanctuary | F, C, A |  |
| 3 | Moria | - | type: mines | F, C, T, A |  |
| 4 | Lothlórien | NaturalPlace | type: Elven forest | F, C, T, A |  |
| 5 | Mordor | Realm | type: land | F, C, T, R, A |  |
| 6 | Middle-earth | - | type: world | F, C, T, R, A | yes |
| 7 | Gondor | Realm | type: kingdom | T, R, A | yes |
| 8 | Rohan | Realm | type: kingdom | T, R, A | yes |
| 9 | Arnor | Realm | type: kingdom | R, A | yes |
| 10 | Ithilien | Realm | type: land | T, R | yes |
| 11 | Bree | Settlement | type: village | F, A | yes |
| 12 | Edoras | Settlement | type: capital | T, A | yes |
| 13 | Minas Tirith | Settlement | type: city | T, R, A | yes |
| 14 | Grey Havens | Settlement † | type: harbour † | R | yes |
| 15 | Bag End | - | type: home | R | yes |
| 16 | Isengard | Stronghold | type: stronghold | T | yes |
| 17 | Orthanc | Stronghold | type: tower | T | yes |
| 18 | Helm's Deep | Stronghold | type: fortress | T, A | yes |
| 19 | Black Gate | Stronghold | type: gate | T, R, A | yes |
| 20 | Cirith Ungol | NaturalPlace | type: pass | T, R | yes |
| 21 | Fangorn Forest | NaturalPlace | type: forest | T, A | yes |
| 22 | Weathertop | NaturalPlace | type: hill | F | yes |
| 23 | Amon Hen | NaturalPlace | type: hill | F | yes |
| 24 | Emyn Muil | NaturalPlace | type: hills | T | yes |
| 25 | Dead Marshes | NaturalPlace | type: marsh | T, A | yes |
| 26 | Mount Doom | NaturalPlace | type: mountain † | F, C, A | yes |
| 27 | Undying Lands | - | type: land over the Sea | R | yes |

### Artifact (7)

| # | name | category | other properties | source | new |
|---|---|---|---|---|---|
| 1 | One Ring | - | type: Ring of Power | F, C, T, R, A |  |
| 2 | Sting | Weapon | type: sword | T | yes |
| 3 | Narsil | Weapon | type: sword | A | yes |
| 4 | Andúril | Weapon | type: sword, alias: Flame of the West | A | yes |
| 5 | Phial of Galadriel | - | type: phial of light | T | yes |
| 6 | Palantír | - | type: seeing-stone | T, A | yes |
| 7 | Ring of Barahir | - | type: heirloom ring | A | yes |

### Event (6)

| # | name | category | other properties | source | new |
|---|---|---|---|---|---|
| 1 | War of the Ring | - | type: war | R, A | yes |
| 2 | Council of Elrond | - | type: council | F | yes |
| 3 | Battle of Helm's Deep | Battle | type: battle | A | yes |
| 4 | Battle of the Pelennor Fields | Battle | type: battle | R, A | yes |
| 5 | Battle of the Morannon | Battle | type: battle | R, A | yes |
| 6 | Scouring of the Shire | - | type: rebellion | R | yes |

## Relationships

Membership and leadership
1. Frodo Baggins -- MEMBER_OF --> Fellowship of the Ring [F, C]
2. Samwise Gamgee -- MEMBER_OF --> Fellowship of the Ring
3. Merry Brandybuck -- MEMBER_OF --> Fellowship of the Ring
4. Pippin Took -- MEMBER_OF --> Fellowship of the Ring
5. Gandalf -- MEMBER_OF --> Fellowship of the Ring
6. Aragorn -- MEMBER_OF --> Fellowship of the Ring
7. Boromir -- MEMBER_OF --> Fellowship of the Ring
8. Legolas -- MEMBER_OF --> Fellowship of the Ring
9. Gimli -- MEMBER_OF --> Fellowship of the Ring
10. Gandalf -- LEADS --> Fellowship of the Ring [C]

Personal ties
11. Frodo Baggins -- HEIR_OF --> Bilbo Baggins [F]
12. Samwise Gamgee -- GARDENER_OF --> Frodo Baggins [F]

The One Ring
13. Sauron -- CREATED --> One Ring [C]
14. One Ring -- FORGED_IN --> Mordor [F]
15. Bilbo Baggins -- POSSESSED --> One Ring [F]
16. Frodo Baggins -- BEARS --> One Ring [F]
17. Boromir -- TRIED_TO_TAKE --> One Ring [F]

Places
18. Frodo Baggins -- LIVES_IN --> The Shire [F]
19. Bilbo Baggins -- LIVES_IN --> The Shire [F]
20. The Shire -- ROUTE_TO {order: 1} --> Rivendell [F]
21. Rivendell -- ROUTE_TO {order: 2} --> Moria [F]
22. Moria -- ROUTE_TO {order: 3} --> Lothlórien [F]
23. Lothlórien -- ROUTE_TO {order: 4} --> Mordor [C]
