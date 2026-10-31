-- Añade el modo 'reflexion' a channels.mode en BDs ya creadas (init.sql solo vale para BDs nuevas).
-- Aplicar primero en dev y después en prod, antes de reiniciar agora-backend:
--   mariadb -u josem -p tertulia_db < backend/db/migrations/001_channels_mode_reflexion.sql
ALTER TABLE channels
  MODIFY mode ENUM('debate','critica','reflexion') NOT NULL DEFAULT 'debate';
