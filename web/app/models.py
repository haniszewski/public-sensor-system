from datetime import datetime
from zoneinfo import ZoneInfo

from geoalchemy2 import Geometry, WKTElement
from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

# GIOS returns local Polish time without timezone info
GIOS_TZ = ZoneInfo("Europe/Warsaw")


# from /station/findAll
class Station(Base):
    __tablename__ = "stations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str]
    city_id: Mapped[int | None]
    city: Mapped[str | None]
    commune: Mapped[str | None]
    county: Mapped[str | None]
    voivodeship: Mapped[str] = mapped_column(index=True)
    street: Mapped[str | None]
    geom = mapped_column(Geometry("POINT", srid=4326), nullable=False)

    sensors: Mapped[list["Sensor"]] = relationship(back_populates="station", cascade="all, delete-orphan")

    @classmethod
    def from_gios(cls, d: dict) -> "Station":
        lon, lat = float(d["WGS84 λ E"]), float(d["WGS84 φ N"])
        return cls(
            id=d["Identyfikator stacji"],
            code=d["Kod stacji"],
            name=d["Nazwa stacji"],
            city_id=d.get("Identyfikator miasta"),
            city=d.get("Nazwa miasta"),
            commune=d.get("Gmina"),
            county=d.get("Powiat"),
            voivodeship=d["Województwo"],
            street=d.get("Ulica"),
            geom=WKTElement(f"POINT({lon} {lat})", srid=4326),  # x = lon, y = lat
        )


# from /station/sensors/{station_id}
# one sensor -> on parma
class Sensor(Base):
    __tablename__ = "sensors"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id", ondelete="CASCADE"), index=True)
    indicator: Mapped[str]
    formula: Mapped[str | None]
    param: Mapped[str] = mapped_column(String(32), index=True)
    indicator_id: Mapped[int | None]
    # manual - lab sensosr no live data- possibel 400
    is_manual: Mapped[bool] = mapped_column(default=False)

    station: Mapped[Station] = relationship(back_populates="sensors")
    measurements: Mapped[list["Measurement"]] = relationship(
        back_populates="sensor", cascade="all, delete-orphan", lazy="noload"
    )

    @classmethod
    def from_gios(cls, d: dict) -> "Sensor":
        return cls(
            id=d["Identyfikator stanowiska"],
            station_id=d["Identyfikator stacji"],
            indicator=d["Wskaźnik"],
            formula=d.get("Wskaźnik - wzór"),
            param=d["Wskaźnik - kod"],
            indicator_id=d.get("Id wskaźnika"),
        )


# hrs from /data/getData/{sensor_id}
# pk (sensor_id, ts)
class Measurement(Base):
    __tablename__ = "measurements"

    sensor_id: Mapped[int] = mapped_column(ForeignKey("sensors.id", ondelete="CASCADE"), primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    value: Mapped[float | None]  # null = no data
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    sensor: Mapped[Sensor] = relationship(back_populates="measurements")

    __table_args__ = (Index("ix_measurements_ts", "ts"),)

    @staticmethod
    def parse_ts(s: str) -> datetime:
        # to polish tz
        return datetime.fromisoformat(s).replace(tzinfo=GIOS_TZ)

    @classmethod
    def from_gios(cls, sensor_id: int, d: dict) -> "Measurement":
        return cls(sensor_id=sensor_id, ts=cls.parse_ts(d["Data"]), value=d["Wartość"])
