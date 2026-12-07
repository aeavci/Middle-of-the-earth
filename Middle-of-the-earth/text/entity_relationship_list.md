# Entity / relationship list

Extracted from `source_texts.md`.
[F] = *The Fellowship of the Ring*, [C] = *Company of the Ring*.

Total: 18 nodes, 23 relationships.

## Labels and properties

| Label | Properties |
|---|---|
| Character | name, race, alias, title |
| Group | name, size, alias |
| Place | name, type |
| Artifact | name, type |

The race of a character is stored as a plain property in the LPG. It only becomes a class (Hobbit, Man, Elf, Dwarf, Wizard) in the ontology of Task 2.

## Nodes

- Character (11): Frodo Baggins (Hobbit), Samwise Gamgee (Hobbit), Merry Brandybuck (Hobbit), Pippin Took (Hobbit), Bilbo Baggins (Hobbit), Gandalf (Wizard), Aragorn (Man, alias Strider), Boromir (Man), Legolas (Elf), Gimli (Dwarf), Sauron (title Dark Lord, race not given in the texts)
- Group (1): Fellowship of the Ring (size 9, alias Nine Walkers)
- Place (5): The Shire, Rivendell, Moria, Lothlórien, Mordor
- Artifact (1): One Ring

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
