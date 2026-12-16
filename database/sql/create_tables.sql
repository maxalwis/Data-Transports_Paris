CREATE TABLE IF NOT EXISTS routes (
    route_id VARCHAR PRIMARY KEY,
    agency_id VARCHAR,
    route_short_name VARCHAR,
    route_long_name VARCHAR,
    route_type INT,
    route_color VARCHAR,
    route_text_color VARCHAR
);

CREATE TABLE IF NOT EXISTS trips (
    trip_id VARCHAR PRIMARY KEY,
    route_id VARCHAR NOT NULL,
    service_id VARCHAR,
    trip_headsign VARCHAR,
    direction_id INT,
    shape_id VARCHAR,
    wheelchair_accessible INT,
    bikes_allowed INT,

    FOREIGN KEY (route_id) REFERENCES routes(route_id)
);

CREATE TABLE IF NOT EXISTS stops (
    stop_id VARCHAR PRIMARY KEY,
    stop_name VARCHAR,
    stop_lon DOUBLE PRECISION,
    stop_lat DOUBLE PRECISION,
    location_type INT,
    parent_station VARCHAR,
    wheelchair_boarding INT
);

CREATE TABLE IF NOT EXISTS stop_times (
    trip_id VARCHAR NOT NULL,
    stop_id VARCHAR NOT NULL,
    stop_sequence INT NOT NULL,
    arrival_time VARCHAR,
    departure_time VARCHAR,
    pickup_type INT,
    drop_off_type INT,
    timepoint INT,

    PRIMARY KEY (trip_id, stop_sequence),
    FOREIGN KEY (trip_id) REFERENCES trips(trip_id),
    FOREIGN KEY (stop_id) REFERENCES stops(stop_id)
);


CREATE TABLE IF NOT EXISTS validations (
    id BIGSERIAL PRIMARY KEY,
    jour DATE NOT NULL,
    code_stif_trns INT NOT NULL,
    code_stif_res VARCHAR NOT NULL,
    code_stif_ligne VARCHAR NOT NULL,
    libelle_ligne VARCHAR NOT NULL,
    id_groupoflines VARCHAR NOT NULL,
    categorie_titre VARCHAR NOT NULL,
    nb_vald BIGINT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_validations_jour
ON validations(jour);

CREATE INDEX IF NOT EXISTS idx_validations_groupoflines
ON validations(id_groupoflines);


CREATE TABLE IF NOT EXISTS disruption_snapshots (
    id BIGSERIAL PRIMARY KEY,
    collected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_updated_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS disruptions (
    id BIGSERIAL PRIMARY KEY,
    snapshot_id BIGINT NOT NULL
        REFERENCES disruption_snapshots(id),
    prim_id VARCHAR NOT NULL,
    title TEXT,
    message TEXT,
    cause VARCHAR,
    severity VARCHAR,
    short_message TEXT,
    last_update VARCHAR
);

CREATE TABLE IF NOT EXISTS disruption_periods (
    id BIGSERIAL PRIMARY KEY,
    disruption_id BIGINT NOT NULL
        REFERENCES disruptions(id),
    period_begin TIMESTAMP,
    period_end TIMESTAMP
);

CREATE TABLE IF NOT EXISTS impacted_objects (
    id BIGSERIAL PRIMARY KEY,
    snapshot_id BIGINT NOT NULL
        REFERENCES disruption_snapshots(id),
    prim_id VARCHAR NOT NULL,
    name VARCHAR,
    type VARCHAR,
    mode VARCHAR,
    network_id VARCHAR
);

CREATE TABLE IF NOT EXISTS disruption_impacted_objects (
    disruption_id BIGINT NOT NULL
        REFERENCES disruptions(id),
    impacted_object_id BIGINT NOT NULL
        REFERENCES impacted_objects(id),
    PRIMARY KEY (disruption_id, impacted_object_id)
);

CREATE INDEX IF NOT EXISTS idx_disruptions_snapshot
ON disruptions(snapshot_id);

CREATE INDEX IF NOT EXISTS idx_disruptions_prim_id
ON disruptions(prim_id);

CREATE INDEX IF NOT EXISTS idx_impacted_objects_snapshot
ON impacted_objects(snapshot_id);
