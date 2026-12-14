
CREATE TABLE routes (
    route_id VARCHAR PRIMARY KEY,
    agency_id VARCHAR,
    route_short_name VARCHAR,
    route_long_name VARCHAR,
    route_type INT,
    route_color VARCHAR,
    route_text_color VARCHAR
);

CREATE TABLE trips (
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

CREATE TABLE stops (
    stop_id VARCHAR PRIMARY KEY,
    stop_name VARCHAR,
    stop_lon DOUBLE PRECISION,
    stop_lat DOUBLE PRECISION,
    location_type INT,
    parent_station VARCHAR,
    wheelchair_boarding INT
);

CREATE TABLE stop_times (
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
