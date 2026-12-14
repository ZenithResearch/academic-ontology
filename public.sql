-- MySQL 8 (InnoDB, utf8mb4_bin database) and SQLite. MAX(rev) is active.
CREATE TABLE course_release (
  course_id VARCHAR(191) NOT NULL,
  rev INTEGER NOT NULL CHECK (rev > 0),
  sha256 CHAR(64) NOT NULL,
  source_bytes LONGBLOB NOT NULL,
  PRIMARY KEY (course_id, rev)
);
CREATE TABLE resource_node (
  course_id VARCHAR(191) NOT NULL,
  rev INTEGER NOT NULL,
  node_id VARCHAR(191) NOT NULL,
  kind VARCHAR(64) NOT NULL,
  title TEXT NOT NULL,
  body LONGTEXT NOT NULL,
  PRIMARY KEY (course_id, rev, node_id),
  FOREIGN KEY (course_id, rev) REFERENCES course_release(course_id, rev)
);
CREATE TABLE resource_edge (
  course_id VARCHAR(191) NOT NULL,
  rev INTEGER NOT NULL,
  source_id VARCHAR(191) NOT NULL,
  predicate VARCHAR(64) NOT NULL,
  target_id VARCHAR(191) NOT NULL,
  ordinal INTEGER,
  PRIMARY KEY (course_id, rev, source_id, predicate, target_id),
  UNIQUE (course_id, rev, source_id, predicate, ordinal),
  FOREIGN KEY (course_id, rev, source_id) REFERENCES resource_node(course_id, rev, node_id),
  FOREIGN KEY (course_id, rev, target_id) REFERENCES resource_node(course_id, rev, node_id)
);
