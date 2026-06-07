-- LLM Hub — initial schema (Postgres). AUTO-GENERATED from llmhub_common.models
-- (SQLAlchemy ORM) so DDL and code never drift. Mirrors architecture §15.3.
-- Apply via the db-migrate Job (helm) or: psql "$DATABASE_URL" -f 0001_init.sql

CREATE TABLE accounts (
	account_id VARCHAR(64) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (account_id)
);

CREATE TABLE teams (
	team_id VARCHAR(64) NOT NULL, 
	account_id VARCHAR(64) NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (team_id), 
	FOREIGN KEY(account_id) REFERENCES accounts (account_id)
);
CREATE INDEX ix_teams_account_id ON teams (account_id);

CREATE TABLE api_keys (
	api_key_hash VARCHAR(128) NOT NULL, 
	account_id VARCHAR(64) NOT NULL, 
	team_id VARCHAR(64), 
	key_prefix VARCHAR(20) NOT NULL, 
	alias VARCHAR(255) NOT NULL, 
	rpm_limit INTEGER NOT NULL, 
	active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (api_key_hash), 
	FOREIGN KEY(account_id) REFERENCES accounts (account_id)
);
CREATE INDEX ix_api_keys_account_id ON api_keys (account_id);
CREATE INDEX ix_api_keys_team_id ON api_keys (team_id);

CREATE TABLE wallets (
	wallet_id VARCHAR(64) NOT NULL, 
	account_id VARCHAR(64) NOT NULL, 
	balance_usd NUMERIC(18, 6) NOT NULL, 
	cash_balance NUMERIC(18, 6) NOT NULL, 
	voucher_balance NUMERIC(18, 6) NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (wallet_id), 
	FOREIGN KEY(account_id) REFERENCES accounts (account_id)
);
CREATE UNIQUE INDEX ix_wallets_account_id ON wallets (account_id);

CREATE TABLE wallet_transactions (
	txn_id VARCHAR(64) NOT NULL, 
	wallet_id VARCHAR(64) NOT NULL, 
	event_id VARCHAR(64) NOT NULL, 
	amount_usd NUMERIC(18, 6) NOT NULL, 
	type VARCHAR(16) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (txn_id), 
	FOREIGN KEY(wallet_id) REFERENCES wallets (wallet_id)
);
CREATE UNIQUE INDEX ix_wallet_transactions_event_id ON wallet_transactions (event_id);
CREATE INDEX ix_wallet_transactions_wallet_id ON wallet_transactions (wallet_id);

CREATE TABLE pricing_plans (
	id SERIAL NOT NULL, 
	pricing_version VARCHAR(64) NOT NULL, 
	model VARCHAR(128) NOT NULL, 
	region VARCHAR(32) NOT NULL, 
	variant VARCHAR(32) NOT NULL, 
	currency VARCHAR(8) NOT NULL, 
	tiers JSON NOT NULL, 
	effective_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	active BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_pricing_scope_ver UNIQUE (model, region, variant, pricing_version)
);
CREATE INDEX ix_pricing_plans_active ON pricing_plans (active);
CREATE INDEX ix_pricing_plans_model ON pricing_plans (model);

CREATE TABLE usage_events (
	event_id VARCHAR(64) NOT NULL, 
	request_id VARCHAR(128) NOT NULL, 
	attempt_no INTEGER NOT NULL, 
	account_id VARCHAR(64) NOT NULL, 
	api_key_hash VARCHAR(128), 
	model VARCHAR(128) NOT NULL, 
	provider VARCHAR(64), 
	region VARCHAR(32) NOT NULL, 
	protocol VARCHAR(16) NOT NULL, 
	input_tokens BIGINT NOT NULL, 
	output_tokens BIGINT NOT NULL, 
	cached_input_tokens BIGINT NOT NULL, 
	cache_creation_tokens BIGINT NOT NULL, 
	reasoning_tokens BIGINT NOT NULL, 
	total_tokens BIGINT NOT NULL, 
	pricing_version VARCHAR(64) NOT NULL, 
	unit_price_snapshot JSON, 
	computed_cost_usd NUMERIC(18, 10) NOT NULL, 
	litellm_response_cost NUMERIC(18, 10), 
	billing_mode VARCHAR(24) NOT NULL, 
	status VARCHAR(16) NOT NULL, 
	charge_status VARCHAR(16) NOT NULL, 
	ts_request_start TIMESTAMP WITH TIME ZONE, 
	ts_request_end TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (event_id)
);
CREATE INDEX ix_usage_events_account_id ON usage_events (account_id);
CREATE INDEX ix_usage_events_charge_status ON usage_events (charge_status);
CREATE INDEX ix_usage_events_model ON usage_events (model);
CREATE INDEX ix_usage_events_request_id ON usage_events (request_id);

CREATE TABLE audit_logs (
	audit_id VARCHAR(64) NOT NULL, 
	actor VARCHAR(128) NOT NULL, 
	action VARCHAR(64) NOT NULL, 
	target VARCHAR(255) NOT NULL, 
	before JSON, 
	after JSON, 
	ts TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (audit_id)
);
CREATE INDEX ix_audit_logs_action ON audit_logs (action);
CREATE INDEX ix_audit_logs_ts ON audit_logs (ts);

