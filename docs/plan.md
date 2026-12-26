# The plan

This is the plan that the project started from, on 26 December 2026. The decisions below
changed it before the work began. [ROADMAP.md](../ROADMAP.md) says what is done and what comes
next, and [decisions/](decisions/) has the reasons for what was decided since.

## Decisions that change it

- **Where queries live (section 9).** In named statements in `.sql` files. A build tool checks
  them with SQLite itself and writes a JSON file, from which the compiler makes typed
  functions. `sql!{}` can come later and use the same checker: when the project started,
  neither compiler gave a rule the text of an island.
- **Where to stop (sections 19 and 22).** For a review once
  [postie](https://github.com/benswift/postie) runs on the library with its fixed statements
  checked. That's M1, M2 and the first part of M4. M3 waits for a program with data that has to
  be migrated, because postie makes its index again instead.
- **Licence and name.** Apache-2.0 with the LLVM exception, like Cinch, and the package
  `benswift/sqlite`, because `cinch/` belongs to Cinch.
- **Speed (section 16).** postie may get at most 5% slower.
- **Full-text search.** The plan doesn't mention FTS5. Its tables can't be STRICT, so they are
  an exception to section 7.
- **Compiler (section 2).** The Rust seed, because programs build with it.
- **Shared SQL code (section 4).** The library uses its own five storage classes. Cinch's
  `effect/sql/backend` is made for databases behind a network, and takes each value through a
  buffer of bytes.
- **Prior art (section 3).** SQLx, SQLDelight, syntaqlite and Cinch's Postgres package before
  M1, and the others when their milestone comes.
- **Documents (section 20).** Compiler bugs are reported to Cinch, with no list of them here.
  The backlog is ROADMAP.md.

## The plan as written

Build a comprehensive, idiomatic, compile-time checked SQLite library
for the Cinch systems programming language (https://cinch.systems).

The ambition is to make this the canonical SQLite package for Cinch,
with a level of sophistication comparable to Cinch's existing PostgreSQL
package, taking full advantage of the language's distinctive features.

Treat this as a serious open-source systems programming project intended
for eventual production use and potential inclusion in the upstream
Cinch repository.

### 1. Design philosophy

The library should be:

- SQLite-native, embracing the capabilities and peculiarities of SQLite.
- SQL-first, allowing developers to write ordinary SQL.
- Statically checked wherever soundly possible.
- STRICT-table-first.
- Resource-safe through Cinch's linear and affine types.
- Explicit about effects, ownership, errors and trust boundaries.
- Compatible with reproducible, hermetic builds.
- Lightweight at runtime.
- Pleasant to use for small applications as well as substantial systems.
- Consistent with the existing Cinch SQL ecosystem.

Prefer compile-time work over runtime work where appropriate.

Avoid unnecessary abstractions, particularly traditional ORM machinery.
Developers should retain visibility into and control over the SQL that
is executed.

The ideal runtime dependency is simply SQLite itself.

### 2. Initial research

Before implementing anything, thoroughly investigate the current state
of Cinch, its compiler, its standard library and its package ecosystem.

Cinch is evolving rapidly. Treat the current source code as authoritative.
Do not assume examples in this prompt are valid contemporary Cinch syntax.

Clone and study:

https://github.com/iand675/cinch

Pay particular attention to:

- packages/postgres/
- packages/postgres/package.toml
- packages/postgres/src/postgres/reflect.cinch
- packages/postgres/src/postgres/catalog.cinch
- packages/postgres/src/postgres/query.cinch
- packages/postgres/src/postgres/sql.cinch
- packages/postgres/src/postgres/meta.cinch
- packages/postgres/src/postgres/migrate.cinch
- packages/postgres/src/postgres/types.cinch
- packages/postgres/src/postgres/parser/
- packages/stdlib/data/sql.cinch
- packages/stdlib/data/sql/dialect.cinch

Investigate the relevant compiler and standard library facilities:

- Foreign function interfaces
- Native linking and pkg-config support
- Package management
- Linear and affine ownership
- Region-scoped resources
- Algebraic effects
- Refinement and dependent types
- Relational metaprogramming
- Compile-time snapshots and replay
- Typed syntax extensions
- Code generation
- Property-based testing
- Deterministic simulation
- State-machine model checking

Determine which features are actually operational in the current
compiler, including any differences between the Rust bootstrap compiler
and the self-hosted compiler.

Build and run representative upstream examples to establish what works.

Search for existing or in-progress SQLite implementations in the Cinch
ecosystem, including upstream branches, issues and pull requests.

Pin a known-working Cinch revision and document the toolchain setup.

### 3. Study relevant prior art

Investigate the following projects, including their source code, tests,
documentation and relevant issue discussions.

#### Cinch PostgreSQL

https://github.com/iand675/cinch/tree/main/packages/postgres

This is the primary architectural reference.

Identify which facilities are genuinely database-independent and can be
reused directly. Identify PostgreSQL-specific assumptions that should
remain separate.

Aim for consistency in naming, API conventions, query syntax, codecs,
resource management and generated declarations.

#### SQLx (Rust)

https://github.com/transact-rs/sqlx

Study:

- Compile-time query checking
- SQLite query description
- Offline compilation
- Prepared statement metadata
- SQLite virtual machine bytecode analysis
- Nullability inference
- Type override mechanisms
- Known limitations and unsound edge cases

#### SQLDelight (Kotlin)

https://github.com/sqldelight/sqldelight

Study:

- SQL as a first-class source language
- Generated application APIs
- Schema snapshots
- Migration verification
- Custom type adapters
- Query invalidation and observation

#### Drift and sqlparser (Dart)

https://github.com/simolus3/drift
https://pub.dev/packages/sqlparser

Study:

- SQLite-specific semantic analysis
- Name and scope resolution
- Type inference
- Parameter inference
- Expression analysis
- Nullability
- Schema-aware diagnostics
- Regression tests

#### CG/SQL and CQL

https://cgsql.dev/

Locate the current maintained implementation as well as the original
Facebook implementation.

Study:

- SQLite semantic analysis
- Static correctness checks
- Schema evolution
- Generated C bindings
- Compiler diagnostics
- Data flow analysis
- Nullability refinement
- Test methodology

#### syntaqlite

https://github.com/LalitMaganti/syntaqlite

Investigate this particularly carefully.

It may provide a way to obtain an accurate SQLite parser derived from
SQLite's own grammar without maintaining an independent SQL parser.

Evaluate:

- Parser-only C library
- Full semantic analysis library
- AST accessibility and traversal
- Source locations
- SQLite version compatibility
- Licensing
- Distribution and build integration
- Cross-compilation implications
- Suitability for compile-time use from Cinch
- Whether generated parser sources could be vendored
- Whether its AST could be translated into a native Cinch representation

Do not commit to this dependency until a working proof of concept has
established its suitability.

#### Additional prior art

Also investigate:

- rusqlite
- sqlc
- Diesel
- GRDB.swift
- zig-sqlite
- sqlite-simple (Haskell)
- Beam and Persistent (Haskell)
- TypedSQL (Prisma)
- Existing SQLite static analysis projects
- SQLite's own test infrastructure

Look for other relevant projects that may have appeared recently.

Respect all upstream licences. Distinguish learning from an
implementation from incorporating its source code.

Produce docs/prior-art.md summarising findings, tradeoffs and adopted
ideas. Keep this document useful to future maintainers.

### 4. Architecture

Develop a modular architecture with clearly separated responsibilities.

The following is a suggested decomposition. Adapt it to actual Cinch
conventions and existing upstream abstractions.

    sqlite
    sqlite/ffi
    sqlite/error
    sqlite/value
    sqlite/types
    sqlite/codec
    sqlite/conn
    sqlite/statement
    sqlite/transaction
    sqlite/backup
    sqlite/dialect
    sqlite/catalog
    sqlite/reflect
    sqlite/parser
    sqlite/analysis
    sqlite/sql
    sqlite/query
    sqlite/migrate
    sqlite/meta
    sqlite/spec

Separate:

1. Raw SQLite C bindings.
2. Safe runtime APIs.
3. Schema representation and introspection.
4. Compile-time metaprogramming.
5. SQL parsing and semantic analysis.
6. Typed query construction.
7. Migration management.
8. Verification and testing.

Users should be able to use the safe runtime API without opting into
compile-time schema reflection.

Avoid duplicating the existing Cinch SQL abstractions.

Where upstream functionality is unnecessarily PostgreSQL-specific,
document potential generalisations. Keep any required upstream changes
small, independently reviewable and clearly separated.

### 5. SQLite runtime

Use the official SQLite C API as the runtime foundation.

Prefer direct Cinch FFI bindings. Small C shims are acceptable where
required by the language or SQLite ABI.

Do not reimplement the SQLite database engine.

Support:

- In-memory and file-backed databases
- Read-only and read-write connections
- URI filenames
- Prepared statements
- Parameter binding
- Named and positional parameters
- NULL, integers, floating-point values, text and blobs
- Streaming and materialised result sets
- Statement reset and reuse
- Transactions
- Nested transactions using savepoints
- Busy timeouts and interruption
- Extended result codes
- Foreign key enforcement
- WAL configuration
- Database backup
- Useful SQLite configuration pragmas

Provide structured errors with as much relevant diagnostic context as
possible.

Preserve SQLite's distinction between:

- SQLite result codes and extended result codes
- SQL NULL and absent rows
- Empty blobs and NULL blobs
- Empty strings and NULL strings
- Text and arbitrary byte sequences
- SQLITE_ROW and SQLITE_DONE

Pay particular attention to:

- SQLite-owned memory lifetimes
- SQLITE_STATIC and SQLITE_TRANSIENT
- Embedded NUL characters
- UTF-8 validity
- Statement finalisation
- Connection closure with outstanding resources
- Error paths during cleanup
- Threading and connection ownership
- Cancellation during execution

Provide both convenient copying APIs and, where soundly expressible,
zero-copy borrowed access to row data.

### 6. Resource safety and effects

Use Cinch's type system to express resource protocols wherever possible.

Explore representations that ensure:

- Connections are closed exactly once.
- Statements are finalised exactly once.
- Statements cannot outlive their connection.
- Borrowed row data cannot outlive the current row.
- Advancing or resetting a statement invalidates borrowed data.
- Transactions cannot silently escape their lexical scope.
- Transactions are committed or rolled back appropriately.
- Statements cannot be used after finalisation.
- Concurrent access respects SQLite's threading model.

Investigate region-scoped APIs, linear handles, typestate and
continuation-based resource management.

Explore distinguishing effects such as:

- Database reads
- Database writes
- Schema modification
- Transaction management

Where useful, distinguish connection capabilities at the type level,
including read-only and read-write access.

Do not claim stronger guarantees than the implementation actually
enforces.

### 7. STRICT-table-first design

Make SQLite STRICT tables a central design feature.

The default schema-reflected API should require STRICT tables for
strongly typed application table bindings.

Support non-STRICT databases through an explicit compatibility mode
with appropriately conservative typing and runtime validation.

Investigate the precise semantics of:

https://sqlite.org/stricttables.html
https://sqlite.org/datatype3.html

The initial mapping should conceptually be:

    INTEGER      -> signed 64-bit integer
    INT          -> signed 64-bit integer
    REAL         -> 64-bit floating-point value
    TEXT         -> String
    BLOB         -> Bytes
    ANY          -> SqliteValue
    nullable T   -> Option T

Use the actual appropriate Cinch types.

Model the distinction between declared types, storage classes,
type affinity and expression result types.

STRICT does not eliminate SQLite's coercion rules or make arbitrary
SQL expressions statically typed.

Handle explicitly:

- Lossless coercion during insertion
- ANY columns
- INTEGER PRIMARY KEY rowid semantics
- INT PRIMARY KEY differences
- WITHOUT ROWID tables
- Composite primary keys
- Generated columns
- Default expressions
- Nullable unique columns
- Views
- Virtual tables
- Legacy databases
- Attached databases

Treat data loaded from an external database as a trust boundary.
Validate values when decoding them, even where the declared schema
provides strong expectations.

### 8. Schema reflection

Implement a schema capture mechanism that integrates with Cinch's
compile-time snapshot facilities.

The preferred workflow is:

1. Developers maintain ordinary SQL migration files.
2. Apply the migrations to a temporary SQLite database.
3. Introspect the resulting schema.
4. Produce a deterministic, versioned schema snapshot.
5. Use Cinch metaprogramming to generate typed declarations.
6. Allow subsequent builds to replay the pinned snapshot without
   requiring a live database.

Also support capturing the schema of an existing database through
explicit developer action.

Investigate:

- sqlite_schema
- PRAGMA table_list
- PRAGMA table_xinfo
- PRAGMA index_list
- PRAGMA index_xinfo
- PRAGMA foreign_key_list
- SQLite column metadata APIs
- Parsing original CREATE statements where necessary

Capture:

- Tables and views
- Column names and declared types
- Nullability
- Primary keys
- Unique constraints
- Foreign keys
- Default values
- Generated columns
- CHECK constraints
- Indexes
- Partial and expression indexes
- STRICT and WITHOUT ROWID flags
- Relevant SQLite version and feature information

Generate idiomatic Cinch declarations for:

- Row types
- Insert types
- Update types
- Table descriptors
- Column descriptors
- Encoders and decoders
- Primary key types
- Relationships where appropriate

Ensure deterministic naming, including handling reserved words,
unusual SQL identifiers and naming collisions.

Support reproducible builds and CI checks for stale snapshots.

Avoid embedding application data or credentials in schema snapshots.

### 9. Compile-time checked SQL

Implement embedded SQL queries following the conventions of the
existing Cinch PostgreSQL package wherever possible.

The following illustrates the desired developer experience and is
not a specification of valid Cinch syntax.

    find-user conn email =
      conn-query conn sql!{
        SELECT id, name, nickname
        FROM users
        WHERE email = ${email}
      }

The compiler should eventually be able to:

- Parse the SQL using the appropriate SQLite grammar.
- Resolve table and column names.
- Resolve aliases and scopes.
- Detect ambiguous references.
- Infer parameter types.
- Check interpolated Cinch values.
- Infer result column types.
- Infer result nullability.
- Infer result cardinality where justified.
- Generate efficient prepared statement execution code.
- Produce diagnostics at the original SQL source locations.

Interpolation of values must use bound parameters.

Keep dynamic identifiers and SQL fragments separate from ordinary
value interpolation. Provide explicit APIs for cases that genuinely
require dynamic SQL.

Support a progressively expanding subset of SQLite SQL:

- SELECT
- INSERT
- UPDATE
- DELETE
- RETURNING
- WHERE
- ORDER BY
- GROUP BY
- HAVING
- LIMIT and OFFSET
- DISTINCT
- Inner and outer joins
- Subqueries
- Common table expressions
- Recursive CTEs
- Compound queries
- Aggregate functions
- Window functions
- UPSERT
- CASE expressions
- CAST
- Built-in scalar functions
- JSON functions

Use a documented support matrix.

Unsupported constructs must produce clear diagnostics or explicitly
fall back to a less precise representation.

Never silently infer an unjustifiably narrow type.

### 10. Semantic analysis

This is a central part of the project.

Investigate a hybrid approach combining:

- SQLite's own statement preparation and validation
- Schema introspection
- SQL AST analysis
- A native Cinch semantic analysis engine
- Optional SQLite bytecode analysis where justified

Prefer stable, documented interfaces where possible.

Explicitly evaluate the tradeoffs between AST-based inference and
SQLite virtual machine bytecode analysis.

Do not assume sqlite3_column_decltype provides sufficient information
for computed expressions.

Develop a sound representation of expression types that can account
for multiple possible storage classes, nullability and uncertainty.

Consider a lattice or abstract interpretation approach.

Handle examples such as:

    COUNT(*)                 -- non-null integer
    SUM(x)                   -- potentially nullable
    TOTAL(x)                 -- floating-point
    AVG(x)                   -- potentially nullable
    x / y                    -- potentially NULL
    x + y                    -- integer overflow may yield REAL
    COALESCE(x, y)           -- nullability depends on arguments
    CASE ... END             -- union of branch possibilities

Investigate flow-sensitive narrowing, for example:

    WHERE nickname IS NOT NULL

should allow a nullable nickname to be treated as non-null in the
appropriate result context.

Account for SQLite's three-valued logic.

Model outer joins correctly, including the introduction of NULL values
for columns declared NOT NULL in their underlying tables.

### 11. Cardinality inference

Where soundly justified, infer whether a query returns:

- Exactly one row
- Zero or one row
- Zero or more rows
- One or more rows

Examples:

    SELECT COUNT(*) FROM users

returns exactly one row.

    SELECT * FROM users WHERE id = ?

returns at most one row when id is a primary key.

    SELECT * FROM users LIMIT 1

returns at most one row.

    SELECT * FROM users

returns zero or more rows.

Account for:

- Aggregate queries with and without GROUP BY
- HAVING
- LIMIT and OFFSET
- Composite uniqueness constraints
- Nullable unique columns
- Partial unique indexes
- Collations
- Join multiplicity
- Compound queries
- Scalar subqueries
- INSERT/UPDATE/DELETE RETURNING

Conservative inference is preferable to unsound inference.

Expose explicit APIs for callers that want runtime cardinality checks.

### 12. Custom types and refinements

Provide extensible codecs for application-specific types.

Investigate support for:

- Booleans
- UUIDs
- Timestamps
- Dates
- JSON
- Enumerations
- Newtypes
- Domain-specific identifiers

Explore generating refinement types from a well-defined,
soundly supported subset of CHECK constraints.

For example:

    age INTEGER NOT NULL CHECK (age BETWEEN 0 AND 150)

could generate an application-level refined integer type.

Similarly:

    status TEXT NOT NULL
      CHECK (status IN ('pending', 'active', 'disabled'))

could generate an enumeration and its codecs.

Account for SQLite's CHECK semantics, including NULL behaviour,
type coercion and externally modified databases.

Do not elevate an unverified database assertion into a proof.

Treat this as an advanced feature built on top of a reliable basic
codec system.

### 13. Typed query builder

In addition to embedded SQL, provide a compositional typed query
builder compatible with Cinch's existing SQL abstractions.

Support:

- Typed table and column references
- Projections
- Predicates
- Joins
- Ordering
- Pagination
- Aggregation
- Inserts, updates and deletes
- RETURNING
- Optional dynamic filtering

Reuse existing dialect capabilities and nullability machinery.

Implement SQLite-specific capability witnesses where appropriate.

Investigate tracking SQLite version-dependent functionality so that
queries requiring newer features can be rejected against older
configured targets.

Keep ordinary embedded SQL a first-class API.

### 14. Migrations

Provide a practical migration framework using ordinary SQL files.

Support:

- Ordered, versioned migrations
- Migration checksums
- Applied migration tracking
- Transactional migration execution where supported
- Schema snapshot generation
- Schema drift detection
- Migration verification in CI
- Detection of modified historical migrations
- Upgrade testing from historical schemas
- Clear failure recovery

Investigate SQLite-specific migration issues, including:

- Limited ALTER TABLE support
- Table reconstruction
- Foreign key enforcement
- Transaction boundaries
- Generated columns
- Preservation of triggers and indexes
- Changes to STRICT typing
- Destructive schema changes

Take inspiration from SQLDelight's migration verification.

### 15. Testing and verification

Treat the test suite as a major project deliverable.

#### Existing test infrastructure

Investigate reusable test suites and datasets, including:

- SQLite's public test suite
- SQLite sqllogictest
- SQLite fuzzing infrastructure
- SQLx SQLite regression tests
- Drift/sqlparser tests
- CG/SQL semantic analysis tests
- syntaqlite parser tests
- Cinch PostgreSQL tests

Check licensing before incorporating external material.

Use existing suites where they meaningfully test our implementation.
Distinguish testing SQLite itself from testing our bindings, analysis
and generated code.

#### Differential testing

Build a differential testing framework that:

1. Generates valid SQLite schemas.
2. Populates them with representative and adversarial values.
3. Generates queries within the supported SQL subset.
4. Runs our static analysis.
5. Executes the queries against real SQLite.
6. Checks observed result types, nullability and cardinality against
   inferred guarantees.

Any observed value outside the inferred type is a correctness bug.

Include tests for:

- Integer boundaries and overflow
- Floating-point behaviour
- NULL propagation
- Empty result sets
- Empty aggregates
- Outer joins
- Unicode and embedded NULs
- Large blobs
- Generated columns
- STRICT coercion
- ANY columns
- Duplicate and nullable unique values
- SQLite version differences

Make randomised tests reproducible with recorded seeds and provide
counterexample minimisation where practical.

#### Compile-time tests

Maintain suites of programs that must compile and programs that must
fail to compile.

Test:

- Incorrect parameter types
- Unknown tables and columns
- Ambiguous names
- Incorrect nullability assumptions
- Resource lifetime violations
- Invalid transaction usage
- Unsupported SQL
- Schema drift

Check diagnostic quality as well as success and failure.

#### Resource safety

Use sanitizers and appropriate native tooling where practical to test
for leaks, use-after-free errors and other FFI mistakes.

#### Formal verification

Use Cinch's state-machine model checking and proof facilities where
they add genuine value.

Investigate modelling:

- Connection lifecycle
- Statement lifecycle
- Transaction and savepoint protocols
- Commit and rollback failure
- SQLITE_BUSY handling
- Interruption
- Resource cleanup during exceptions

Prefer verification connected to actual implementation code over
unrelated illustrative models.

Document precisely what has and has not been verified.

### 16. Performance

Build reproducible benchmarks covering:

- Connection establishment
- Prepared statement execution
- Repeated inserts in a transaction
- Point lookups
- Result streaming
- Large result decoding
- Blob access
- Statement reuse
- Compile-time schema processing
- Compile-time query analysis

Compare against equivalent direct SQLite C implementations and,
where practical, rusqlite.

Avoid unnecessary allocation, copying and runtime reflection.

Measure before optimising.

### 17. Developer experience

Provide:

- A clear README
- A getting-started tutorial
- API documentation
- A design and architecture document
- A guide to schema reflection
- A migration guide
- A STRICT typing guide
- A SQL feature support matrix
- A description of static guarantees and limitations
- A contributor guide
- Runnable examples
- A troubleshooting guide

Include substantial examples such as:

- A small command-line todo application
- A relational blog database
- A database with custom codecs and CHECK constraints
- A content-addressed blob store
- A migration across multiple schema versions
- A streaming query over a large dataset

The examples should compile and run in CI.

### 18. Development environment

Prioritise:

- Apple Silicon macOS
- Linux x86-64
- Linux ARM64

Use mise for toolchain management and task orchestration where
practical.

Provide convenient tasks such as:

    mise run setup
    mise run build
    mise run test
    mise run test:compile-fail
    mise run test:differential
    mise run test:integration
    mise run bench
    mise run docs
    mise run check

Use the official Cinch formatter and package conventions.

Support both system SQLite and, where practical, a pinned SQLite
amalgamation for reproducible testing.

Keep compiler and dependency versions explicit.

### 19. Implementation strategy

Work incrementally through the following milestones.

#### M0 — Research and feasibility

- Establish a working Cinch toolchain.
- Build and inspect the upstream PostgreSQL package.
- Investigate existing SQL infrastructure.
- Complete the prior-art review.
- Prove SQLite FFI interoperability.
- Prove compile-time metaprogramming feasibility.
- Evaluate syntaqlite integration.
- Produce an architecture proposal and implementation backlog.

#### M1 — Safe runtime library

- Connections
- Statements
- Parameters
- Row decoding
- Transactions
- Errors
- Resource ownership
- Basic integration tests

Deliver a useful standalone SQLite library at this point.

#### M2 — Schema reflection

- Schema introspection
- Deterministic snapshots
- STRICT type mapping
- Generated records
- Generated codecs
- Compile-time schema dependencies

#### M3 — Migration infrastructure

- Migration runner
- Snapshot generation
- Migration verification
- Schema drift detection

#### M4 — Compile-time SQL

- Parser integration
- Embedded SQL syntax
- Name resolution
- Simple parameter checking
- Simple result typing
- Prepared statement code generation

Deliver an end-to-end working example as early as possible.

#### M5 — Advanced semantic analysis

- Expression inference
- Joins
- Nullability inference
- Cardinality inference
- Aggregates
- Subqueries
- CTEs
- Differential testing

#### M6 — Typed query builder

- Shared SQL abstractions
- SQLite dialect implementation
- Compositional queries
- Capability tracking

#### M7 — Advanced type-system features

- Custom codecs
- CHECK-derived refinements
- Generated enumerations
- Effect tracking
- Protocol verification

#### M8 — Hardening

- Expanded compatibility testing
- Performance benchmarks
- Documentation
- Examples
- Packaging
- Upstream contribution preparation

### 20. Working conventions

Maintain the following project documents throughout development:

    README.md
    AGENTS.md
    ROADMAP.md
    docs/prior-art.md
    docs/architecture.md
    docs/decisions/
    docs/guarantees.md
    docs/sql-support.md
    docs/compiler-issues.md

Maintain a durable, prioritised backlog with explicit acceptance
criteria and dependencies between tasks.

Record significant architectural decisions and their rationale.

Make small, coherent, independently reviewable changes.

Keep the project buildable at milestone boundaries.

If a Cinch compiler bug blocks progress:

1. Produce a minimal reproducer.
2. Verify it against the pinned compiler revision.
3. Investigate whether upstream has already resolved it.
4. Record it in docs/compiler-issues.md.
5. Develop a minimal workaround or isolated compiler fix where feasible.
6. Continue independent implementation work.

Do not silently replace the Cinch implementation with another language
because a compiler feature is incomplete.

Build-time helper programs and small FFI shims are acceptable when
justified and documented.

Do not invent compiler functionality or present pseudocode as working
Cinch.

Do not publish packages, open upstream issues or submit pull requests
without explicit authorisation.

### 21. Definition of success

A developer should ultimately be able to:

1. Create a directory of ordinary SQLite migrations.
2. Define STRICT tables using ordinary SQL.
3. Add this package to a Cinch project.
4. Generate or capture a reproducible schema snapshot.
5. Write embedded SQL queries directly in Cinch.
6. Receive useful compile-time errors for invalid queries.
7. Obtain inferred parameter, row, nullability and cardinality types.
8. Execute efficient prepared statements.
9. Rely on Cinch to enforce resource ownership protocols.
10. Verify schema changes and migrations in CI.
11. Build the application offline without access to a live database.

The resulting package should feel like a natural part of Cinch.

### 22. Begin

Start by investigating the current Cinch source tree and establishing
a working development environment.

Produce a concise research report and architecture plan, then proceed
directly into implementation.

Do not stop after planning. Work through the milestones autonomously,
validating each increment against the real compiler and SQLite engine.

Prioritise working, tested, end-to-end functionality early.

When faced with architectural uncertainty, build small experiments to
resolve it. Document the evidence and make a reasoned decision.

The goal is a genuinely useful, maintainable SQLite library that
demonstrates what is distinctive about Cinch as a systems programming
language.
