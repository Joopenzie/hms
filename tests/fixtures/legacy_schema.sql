-- Legacy HMS schema, copied verbatim from the DDL part of HMS.db.sql (upstream 25d5867).
-- Until #8 the legacy package queried the database while it was imported (finding F16), so the
-- test harness builds this schema BEFORE importing hms. `flask init-db` builds the same tables from Models.py.
CREATE TABLE IF NOT EXISTS "patient_test" (
	"id"	INTEGER NOT NULL,
	"patient_id"	INTEGER NOT NULL,
	"test_id"	INTEGER NOT NULL,
	PRIMARY KEY("id")
);
CREATE TABLE IF NOT EXISTS "diagnosis" (
	"id"	INTEGER NOT NULL,
	"test_name"	VARCHAR(45) NOT NULL,
	"test_amount"	INTEGER NOT NULL,
	PRIMARY KEY("id")
);
CREATE TABLE IF NOT EXISTS "medicine" (
	"id"	INTEGER NOT NULL,
	"medicine_name"	VARCHAR(45) NOT NULL,
	"medicine_amount"	INTEGER NOT NULL,
	"medicine_quantity"	INTEGER NOT NULL,
	PRIMARY KEY("id")
);
CREATE TABLE IF NOT EXISTS "patient__medicine" (
	"id"	INTEGER NOT NULL,
	"patient_id"	INTEGER NOT NULL,
	"medicine_id"	INTEGER NOT NULL,
	"medicine_quantity"	INTEGER NOT NULL,
	PRIMARY KEY("id")
);
CREATE TABLE IF NOT EXISTS "patient_details" (
	"id"	INTEGER NOT NULL,
	"name"	VARCHAR(45) NOT NULL,
	"age"	INTEGER NOT NULL,
	"ssn_id"	VARCHAR(45) NOT NULL UNIQUE,
	"admission_date"	DATE NOT NULL,
	"bed_type"	VARCHAR(45) NOT NULL,
	"address"	VARCHAR(45) NOT NULL,
	"city"	VARCHAR(45) NOT NULL,
	"state"	VARCHAR(45) NOT NULL,
	"status"	VARCHAR(45) NOT NULL,
	PRIMARY KEY("id")
);
CREATE TABLE IF NOT EXISTS "user_store" (
	"id"	INTEGER NOT NULL,
	"login"	VARCHAR(45) NOT NULL,
	"password"	VARCHAR(45) NOT NULL,
	"date_created"	DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
	PRIMARY KEY("id")
);
