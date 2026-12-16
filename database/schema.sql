-- MedStrat AI — PostgreSQL schema (blueprint section 4)
-- Store assumptions separately from calculated outputs for reproducibility.
-- Add PostGIS later if geographic queries are needed.

CREATE TABLE regions (
    region_id        SERIAL PRIMARY KEY,
    region_name      TEXT NOT NULL UNIQUE,
    population       BIGINT CHECK (population > 0),
    area_km2         NUMERIC CHECK (area_km2 > 0),
    capital_lat      NUMERIC,
    capital_lon      NUMERIC,
    data_source      TEXT NOT NULL,
    data_status      TEXT NOT NULL CHECK (data_status IN ('observed','estimated','synthetic_demo')),
    recorded_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE healthcare_facilities (
    facility_id      SERIAL PRIMARY KEY,
    region_id        INTEGER NOT NULL REFERENCES regions(region_id),
    facility_name    TEXT,
    facility_type    TEXT NOT NULL,
    latitude         NUMERIC,
    longitude        NUMERIC,
    data_source      TEXT NOT NULL,
    recorded_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE business_projects (
    project_id         SERIAL PRIMARY KEY,
    business_type      TEXT NOT NULL,
    region_id          INTEGER REFERENCES regions(region_id),
    initial_investment NUMERIC NOT NULL CHECK (initial_investment >= 0),
    currency           TEXT NOT NULL DEFAULT 'MAD',
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE financial_assumptions (
    assumption_id              SERIAL PRIMARY KEY,
    project_id                 INTEGER NOT NULL REFERENCES business_projects(project_id),
    monthly_rent               NUMERIC NOT NULL CHECK (monthly_rent >= 0),
    monthly_staff_cost         NUMERIC NOT NULL CHECK (monthly_staff_cost >= 0),
    other_fixed_monthly        NUMERIC NOT NULL CHECK (other_fixed_monthly >= 0),
    avg_price_per_service      NUMERIC NOT NULL CHECK (avg_price_per_service > 0),
    variable_cost_per_service  NUMERIC NOT NULL CHECK (variable_cost_per_service >= 0),
    expected_services_monthly  NUMERIC NOT NULL CHECK (expected_services_monthly >= 0),
    assumption_status          TEXT NOT NULL DEFAULT 'synthetic_demo'
);

CREATE TABLE financial_scenarios (
    scenario_id        SERIAL PRIMARY KEY,
    project_id         INTEGER NOT NULL REFERENCES business_projects(project_id),
    scenario_name      TEXT NOT NULL,
    customer_volume    NUMERIC NOT NULL,
    monthly_revenue    NUMERIC NOT NULL,
    monthly_profit     NUMERIC NOT NULL,
    break_even_volume  NUMERIC,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE market_analysis (
    analysis_id         SERIAL PRIMARY KEY,
    region_id           INTEGER NOT NULL REFERENCES regions(region_id),
    demand_score        NUMERIC NOT NULL,
    competition_score   NUMERIC NOT NULL,
    opportunity_score   NUMERIC NOT NULL,
    weights_json        JSONB NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
