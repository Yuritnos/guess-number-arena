CREATE TABLE players (
  owner TEXT PRIMARY KEY NOT NULL,
  revision INTEGER NOT NULL,
  payload TEXT NOT NULL,
  updated INTEGER NOT NULL
);
--> statement-breakpoint
CREATE TABLE tickets (
  owner TEXT PRIMARY KEY NOT NULL,
  id TEXT NOT NULL,
  started INTEGER NOT NULL,
  name TEXT NOT NULL,
  alias TEXT NOT NULL
);
--> statement-breakpoint
CREATE TABLE entries (
  alias TEXT PRIMARY KEY NOT NULL,
  name TEXT NOT NULL,
  id TEXT UNIQUE NOT NULL,
  owner TEXT NOT NULL,
  report TEXT NOT NULL,
  points INTEGER NOT NULL,
  updated INTEGER NOT NULL
);
--> statement-breakpoint
CREATE INDEX ordered_scores ON entries(points DESC, updated);
--> statement-breakpoint
CREATE INDEX owned_entries ON entries(owner);
