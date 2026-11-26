-- Executado só na primeira criação do volume do banco (docker-entrypoint-initdb.d).
-- Cria o banco separado usado pelos testes de integração.
CREATE DATABASE parkfinder_test OWNER parkfinder;
\c parkfinder_test
CREATE EXTENSION IF NOT EXISTS postgis;
