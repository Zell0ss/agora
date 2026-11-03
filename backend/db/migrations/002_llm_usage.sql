-- Gasto de las llamadas de utilidad (compresión y síntesis), que suma al total del canal (D21).
-- Aplicar primero en dev (scripts/crear_bd_dev.sh lo hace) y en prod al cerrar la fase 1:
--   mariadb -u josem -p tertulia_db < backend/db/migrations/002_llm_usage.sql
CREATE TABLE IF NOT EXISTS llm_usage (
  id          BIGINT AUTO_INCREMENT PRIMARY KEY,
  channel_id  INT NOT NULL,
  kind        ENUM('compresion','sintesis') NOT NULL,
  model       VARCHAR(64) NOT NULL,
  tokens_in   INT NULL,
  tokens_out  INT NULL,
  cost_usd    DECIMAL(10,6) NOT NULL,
  created_at  TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  KEY idx_channel (channel_id),
  FOREIGN KEY (channel_id) REFERENCES channels(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
