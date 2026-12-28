"""Acilista kosan, TEKRARLANABILIR sema gocleri.

`infra/postgres/init.sql` yalnizca veritabani birimi BOSKEN calisir. Bu
projenin calisan kurulumunda 1700'den fazla olay var; init.sql'i
degistirmek o kuruluma hicbir sey yapmaz. Dolayisiyla yeni bir sutun iki
yere birden yazilmalidir: init.sql (temiz kurulum) ve buraya (var olan
kurulum).

Buradaki her ifade IDEMPOTENT olmak zorundadir -- her acilista yeniden
kosar. `IF NOT EXISTS` kullanilamayan yerlerde (CHECK kisiti) once
`DROP CONSTRAINT IF EXISTS` yapilir.

Alembic kurulmadi: bu proje tek semali, tek gelistiricili ve gocleri
ileriye dogru. Alembic'in surum grafigi, cakisma cozumu ve ayri komut
satiri burada karsiligi olmayan bir maliyettir. Goc sayisi artarsa
yukseltme yolu odur.
"""

from __future__ import annotations

from sqlalchemy import text

from api.db.postgres import engine

# (ad, SQL) -- ad yalnizca hata mesajinda gecer.
MIGRATIONS: list[tuple[str, str]] = [
    (
        # Asama 12.3: Kur/Birak anahtari (TEZ_KAPSAM.txt Faz 1).
        # Varsayilan TRUE = Koruma: gocten sonra sistem kendiliginden
        # sessizlesmemeli, davranis degismeden kalmali.
        "detection_settings.armed",
        "ALTER TABLE detection_settings "
        "ADD COLUMN IF NOT EXISTS armed BOOLEAN NOT NULL DEFAULT TRUE",
    ),
    (
        # 'skipped': Evde modunda bastirilan bildirim. Kayit BIRAKILIR --
        # bir guvenlik sisteminde "alarm gonderilmedi" bilgisi, gonderildi
        # bilgisi kadar denetlenebilir olmalidir.
        "notifications.status CHECK",
        "ALTER TABLE notifications DROP CONSTRAINT IF EXISTS notifications_status_check",
    ),
    (
        "notifications.status CHECK (yeni)",
        "ALTER TABLE notifications ADD CONSTRAINT notifications_status_check "
        "CHECK (status IN ('sent', 'failed', 'skipped'))",
    ),
    (
        # Asama 13.4: dusme sonrasi izleme sonucu. NULL = FALL degil ya da
        # sonuc henuz yok.
        "events.fall_outcome",
        "ALTER TABLE events ADD COLUMN IF NOT EXISTS fall_outcome VARCHAR(10)",
    ),
    (
        "events.fall_outcome CHECK",
        "ALTER TABLE events DROP CONSTRAINT IF EXISTS events_fall_outcome_check",
    ),
    (
        "events.fall_outcome CHECK (yeni)",
        "ALTER TABLE events ADD CONSTRAINT events_fall_outcome_check "
        "CHECK (fall_outcome IN ('down', 'recovered', 'unknown'))",
    ),
    (
        # Asama 14.5: Gemini gorsel dogrulamasi. NULL = dogrulanmadi.
        "events.verify_*",
        "ALTER TABLE events ADD COLUMN IF NOT EXISTS verify_verdict VARCHAR(10), "
        "ADD COLUMN IF NOT EXISTS verify_conf REAL, "
        "ADD COLUMN IF NOT EXISTS verify_reason TEXT, "
        "ADD COLUMN IF NOT EXISTS verify_image VARCHAR(5)",
    ),
    (
        "events.verify_verdict CHECK",
        "ALTER TABLE events DROP CONSTRAINT IF EXISTS events_verify_verdict_check",
    ),
    (
        "events.verify_verdict CHECK (yeni)",
        "ALTER TABLE events ADD CONSTRAINT events_verify_verdict_check "
        "CHECK (verify_verdict IN ('evet', 'hayir', 'belirsiz', 'yok'))",
    ),
    (
        # Asama 15: bilinen kisi + kritik filtre. Varsayilan FALSE = davranis degismez.
        "detection_settings.critical_only",
        "ALTER TABLE detection_settings "
        "ADD COLUMN IF NOT EXISTS critical_only BOOLEAN NOT NULL DEFAULT FALSE",
    ),
    (
        "evidence.persons",
        "ALTER TABLE evidence ADD COLUMN IF NOT EXISTS persons JSONB",
    ),
    (
        "events.persons",
        "ALTER TABLE events ADD COLUMN IF NOT EXISTS persons JSONB",
    ),
    (
        "known_persons",
        "CREATE TABLE IF NOT EXISTS known_persons ("
        "id SERIAL PRIMARY KEY, name VARCHAR(80) NOT NULL, "
        "consent BOOLEAN NOT NULL CHECK (consent), "
        "created_by INT REFERENCES users(id) ON DELETE SET NULL, "
        "created_at TIMESTAMPTZ NOT NULL DEFAULT now())",
    ),
    (
        "face_embeddings",
        "CREATE TABLE IF NOT EXISTS face_embeddings ("
        "id SERIAL PRIMARY KEY, "
        "person_id INT NOT NULL REFERENCES known_persons(id) ON DELETE CASCADE, "
        "embedding BYTEA NOT NULL, face_px INT NOT NULL, "
        "created_at TIMESTAMPTZ NOT NULL DEFAULT now())",
    ),
    (
        # Asama 17: hareketli kamera korumasi (varsayilan kapali) ve zemin kalibrasyonu.
        "cameras.motion_guard",
        "ALTER TABLE cameras ADD COLUMN IF NOT EXISTS motion_guard BOOLEAN NOT NULL DEFAULT FALSE",
    ),
    (
        "cameras.ground_calib",
        "ALTER TABLE cameras ADD COLUMN IF NOT EXISTS ground_calib JSONB",
    ),
    (
        # Asama 14B: 1.20 ve 1.50 yuruyuste RUN uretiyordu (vision/rules/engine.py).
        # Her acilista kosar: ikisi artik elle de secilemez (panelde alani yok).
        # updated_at ilerlemezse calisan hat yeni esigi okumaz.
        "detection_settings.run_gait_speed -> 1.90",
        "UPDATE detection_settings SET run_gait_speed = 1.90, updated_at = now() "
        "WHERE run_gait_speed IN (1.20, 1.50)",
    ),
    (
        "detection_settings.run_gait_speed varsayilan",
        "ALTER TABLE detection_settings ALTER COLUMN run_gait_speed SET DEFAULT 1.90",
    ),
    (
        "face_embeddings idx",
        "CREATE INDEX IF NOT EXISTS idx_face_embeddings_person ON face_embeddings (person_id)",
    ),
]


def run_migrations() -> list[str]:
    """Uygulanan goclerin adlarini doner. Tek bir goc patlarsa digerleri
    denenmeye devam eder ve hata basilir: API'nin acilmasini engellemek,
    tek bir sutun yuzunden tum sistemi durdurmak olurdu."""
    applied: list[str] = []
    for name, sql in MIGRATIONS:
        # HER GOC AYRI ISLEMDE: PostgreSQL'de bir ifade patlayinca islem
        # iptal olur ve ayni islemdeki sonraki ifadeler de "current
        # transaction is aborted" ile duser. Tek begin() bloguna almak,
        # ilk hatanin geri kalan goclerin hepsini sessizce goturmesi
        # demekti.
        try:
            with engine.begin() as conn:
                conn.execute(text(sql))
            applied.append(name)
        except Exception as exc:  # noqa: BLE001
            print(f"  [migrate] {name} uygulanamadi: {exc}")
    return applied
