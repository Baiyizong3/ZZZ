#!/bin/sh

set -e

export PGUSER="$POSTGRES_USER"

"${psql[@]}" <<- 'EOSQL'
CREATE SCHEMA postgres authorization postgres;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE TABLE postgres.tb_core(
  image_id  uuid  PRIMARY KEY,
  image_id_original  uuid,
  image_name  text,
  image_createtime  timestamp,
  whetheroperate  bool,
  operation_list  text[],
  image_url  text);
CREATE TABLE postgres.tb_select(
  image_id  uuid,
  image_name  text,
  image_satellite  text,
  image_sensor  text,
  image_cloud_percent  float8,
  image_date  timestamp,
  jpg_url  text,
  png_url  text,
  geometry  geometry(Geometry,4326),
  image_extent  float[],
  related_id_list  text[],
  image_url  text,
  CONSTRAINT tb_select_pkey PRIMARY KEY(image_id,image_satellite,image_sensor)
  ) PARTITION BY LIST(image_satellite);
CREATE INDEX select_gist ON tb_select USING GIST(geometry,image_date);
CREATE TABLE postgres.tb_calculte(
  image_id  uuid  PRIMARY KEY,
  image_name  text,
  image_satellite  text,
  image_sensor  text,
  topleftlat  float8,
  topleftlon  float8,
  toprightlat  float8,
  toprightlon  float8,
  bottomrightlat  float8,
  bottomrightlon  float8,
  bottomleftlat  float8,
  bottomleftlon  float8,
  solar_z  float8,
  solar_a  float8,
  centertime  timestamp
  );
CREATE TABLE postgres.tb_log(
  image_id  uuid  PRIMARY KEY,
  image_id_original  uuid,
  image_name  text,
  operate  text,
  operate_time  timestamp,
  user_name  text,
  feedback  text
  );
CREATE TABLE postgres.tb_user(
  user_name  text  PRIMARY KEY,
  authority  int,
  registration  timestamp);
EOSQL