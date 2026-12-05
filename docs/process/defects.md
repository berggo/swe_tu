# Defect log

Severity reflects the effect on a desk operation. High includes loss of a seat or an incorrect admission. Medium includes a violated persisted rule or a misleading operator result. Low includes documentation or verification gaps.

| ID | Description and impact | Severity | Discovery and actual evidence | Fix and regression | Status |
| --- | --- | --- | --- | --- | --- |
| D-01 | The SQLite holder constraint accepted trailing data after an embedded zero character. The service validator already rejected this input. A direct fixture write could violate the storage contract. | Medium | A schema review followed by a direct insert returned a stored holder containing the code, a zero character and trailing text. | Add an explicit zero-character check to the schema. T29 must reject the insert and leave the roster empty. | Fixed |
| D-02 | The issue decision table covered a duplicate with seats left, while the original T06 only exercised duplicates at capacity. A precedence regression at a partly full event could escape that test. | Low | Compared the T06 fixture capacity of one with the “Either” cell in the plan. | Exercise both capacities 1 and 2, before and after entry. T06 checks four duplicate results. | Fixed |
| D-03 | The initial architecture overview omitted the CLI dependency that opens and closes Store. This obscured ownership of the connection. | Low | Compared A1 with the closing(Store(...)) block in src/cli.py during the final review. | Added the lifecycle dependency to A1 and its caption. Verified the export against the updated SVG. | Fixed |
