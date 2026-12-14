-- Different database per learner. No cascade or shared credentials with course imports.
CREATE TABLE learner_record (
  record_id VARCHAR(191) PRIMARY KEY NOT NULL,
  course_id VARCHAR(191) NOT NULL,
  origin_rev INTEGER NOT NULL,
  target_id VARCHAR(191) NOT NULL,
  kind VARCHAR(24) NOT NULL CHECK (kind IN ('annotation','progress','note','question','evidence')),
  payload LONGTEXT NOT NULL,
  related_record VARCHAR(191),
  FOREIGN KEY (related_record) REFERENCES learner_record(record_id)
);
