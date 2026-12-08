-- Database: sportagora

-- DROP DATABASE IF EXISTS sportagora;

CREATE DATABASE sportagora
    WITH
    OWNER = postgres
    ENCODING = 'UTF8'
    LC_COLLATE = 'Portuguese_Brazil.1252'
    LC_CTYPE = 'Portuguese_Brazil.1252'
    LOCALE_PROVIDER = 'libc'
    TABLESPACE = pg_default
    CONNECTION LIMIT = -1
    IS_TEMPLATE = False;

CREATE TYPE PERMISSION_TYPES as ENUM ('comum', 'organizador', 'administrador');
CREATE TYPE ACCOUNT_STATUS as ENUM('desativada', 'ativada', 'excluida');

CREATE TABLE users (
	id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	name VARCHAR(60) NOT NULL,
	email VARCHAR(100) NOT NULL UNIQUE,
	password_hash TEXT NOT NULL,
	birth_date DATE,
	icon VARCHAR(255),
	banner VARCHAR(255),
	permission PERMISSION_TYPES NOT NULL DEFAULT 'comum' ,
	created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
	deleted_at TIMESTAMPTZ,
	status ACCOUNT_STATUS NOT NULL DEFAULT 'desativada'
);

CREATE TABLE sports (
	id SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	name VARCHAR(30) NOT NULL UNIQUE,
	icon VARCHAR(255),
	banner VARCHAR(255)
);

CREATE TABLE address (
	id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	cep CHAR(8),
	street VARCHAR(100),
	district VARCHAR(100),
	house_number VARCHAR(6),
	complement VARCHAR(100),
	uf CHAR(2),
	city VARCHAR(30),
	latitude DOUBLE PRECISION,
	longitude DOUBLE PRECISION
);

CREATE TABLE events (
	id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	user_id BIGINT NOT NULL,
	sport_id SMALLINT NOT NULL,
	address_id BIGINT NOT NULL,
	title VARCHAR(100) NOT NULL,
	description VARCHAR(5000) NOT NULL,
	starts_at TIMESTAMPTZ NOT NULL,
	ends_at TIMESTAMPTZ NOT NULL,
	created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
	updated_at TIMESTAMPTZ,
	active BOOL NOT NULL DEFAULT True,
	
	CONSTRAINT fk_events_user
		FOREIGN KEY (user_id)
		REFERENCES users (id)
		ON DELETE RESTRICT,
	CONSTRAINT fk_events_sport
		FOREIGN KEY (sport_id)
		REFERENCES sports (id)
		ON DELETE RESTRICT,
	CONSTRAINT fk_events_address
		FOREIGN KEY (address_id)
		REFERENCES address (id)
		ON DELETE RESTRICT,
	CONSTRAINT ck_events_dates 
		CHECK (ends_at > starts_at)
);

CREATE TABLE tickets (
	id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	event_id BIGINT NOT NULL,
	name VARCHAR(30) NOT NULL,
	value NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (value >= 0),
	quantity INT NOT NULL DEFAULT 0 CHECK(quantity >= 0),
	sold INT NOT NULL DEFAULT 0 CHECK(sold <= quantity) CHECK (sold >= 0),

	CONSTRAINT fk_tickets_event
		FOREIGN KEY (event_id)
		REFERENCES events (id)
		ON DELETE CASCADE
);

CREATE TABLE registrations (
	id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	user_id BIGINT NOT NULL,
	ticket_id BIGINT NOT NULL,
	created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
	paid_at TIMESTAMPTZ,
	used_at TIMESTAMPTZ,
	price NUMERIC(10,2) NOT NULL CHECK (price >= 0),

	CONSTRAINT fk_registrations_user
		FOREIGN KEY (user_id)
		REFERENCES users (id)
		ON DELETE RESTRICT,

	CONSTRAINT fk_registrations_ticket
		FOREIGN KEY (ticket_id)
		REFERENCES tickets (id)
		ON DELETE RESTRICT
);

CREATE INDEX idx_events_user_id ON events (user_id);
CREATE INDEX idx_events_starts ON events (starts_at);
CREATE INDEX idx_events_sport_starts ON events (sport_id, starts_at);
CREATE INDEX idx_address_uf_city ON address (uf, city);
CREATE INDEX idx_registrations_user ON registrations (user_id);
CREATE INDEX idx_registrations_ticket ON registrations (ticket_id);
CREATE INDEX idx_tickets_event ON tickets (event_id);

