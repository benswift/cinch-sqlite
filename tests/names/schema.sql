-- A column for each word that Cinch reserves
CREATE TABLE reserved (
  "as" INT, "case" INT, "catch" INT, "ccall" INT, "class" INT, "codata" INT, "component" INT,
  "contract" INT, "corec" INT, "data" INT, "do" INT, "effect" INT, "else" INT, "erased" INT,
  "export" INT, "extend" INT, "fact" INT, "forall" INT, "foreign" INT, "forget" INT, "generate" INT,
  "handle" INT, "handler" INT, "if" INT, "import" INT, "in" INT, "infix" INT, "infixl" INT, "infixr"
  INT, "instance" INT, "law" INT, "let" INT, "letrec" INT, "macro" INT, "meta" INT, "module" INT,
  "of" INT, "opaque" INT, "own" INT, "prim" INT, "proof" INT, "record" INT, "refine" INT, "refines"
  INT, "resolve" INT, "resume" INT, "return" INT, "rewrite" INT, "signature" INT, "snapshot" INT,
  "spec" INT, "stage" INT, "target" INT, "then" INT, "try" INT, "type" INT, "upgrade" INT, "using"
  INT, "when" INT, "where" INT, "with" INT
) STRICT;

CREATE TABLE io (map INTEGER PRIMARY KEY, value TEXT NOT NULL, "row" INT NOT NULL DEFAULT 1, given TEXT, _private INT) STRICT;
