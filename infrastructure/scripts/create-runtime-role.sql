\set ON_ERROR_STOP on

\if :{?runtime_role}
\else
  \echo 'runtime_role variable is required'
  \quit 3
\endif
\if :{?runtime_password}
\else
  \echo 'runtime_password variable is required'
  \quit 3
\endif
\if :{?migration_role}
\else
  \echo 'migration_role variable is required'
  \quit 3
\endif

CREATE ROLE :"runtime_role"
    LOGIN
    PASSWORD :'runtime_password'
    NOSUPERUSER
    NOBYPASSRLS
    NOCREATEDB
    NOCREATEROLE;

GRANT USAGE ON SCHEMA identity TO :"runtime_role";
GRANT USAGE ON SCHEMA org TO :"runtime_role";
GRANT USAGE ON SCHEMA device TO :"runtime_role";
GRANT USAGE ON SCHEMA catalog TO :"runtime_role";
GRANT USAGE ON SCHEMA source TO :"runtime_role";
GRANT USAGE ON SCHEMA recon TO :"runtime_role";
GRANT USAGE ON SCHEMA ops TO :"runtime_role";

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA org TO :"runtime_role";

ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_role" IN SCHEMA identity
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"runtime_role";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_role" IN SCHEMA org
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"runtime_role";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_role" IN SCHEMA device
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"runtime_role";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_role" IN SCHEMA catalog
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"runtime_role";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_role" IN SCHEMA source
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"runtime_role";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_role" IN SCHEMA recon
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"runtime_role";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_role" IN SCHEMA ops
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"runtime_role";

GRANT EXECUTE ON FUNCTION device.authenticate_credential(text) TO :"runtime_role";
