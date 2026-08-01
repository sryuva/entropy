"""Build a runnable single-zone EnergyPlus model from a Building via eppy.

v0 geometry is a rectangular single-zone "shoebox": real simulation, real
weather, with the building's MEASURED envelope parameters driving the model:

- wall/roof U-factors  -> Material:NoMass thermal resistance (R = 1/U)
- fenestration U, SHGC -> WindowMaterial:SimpleGlazingSystem
- WWR                  -> window strip sized per facade
- lighting LPD         -> Lights W/m2 (from extras['lpd_w_m2'] if present)

Documented modeling simplifications (v0):
- Single thermal zone, ideal-loads HVAC (no plant model yet)
- Equipment load assumed 10 W/m2, occupancy 10 m2/person, office schedule
  9:00-18:00 weekdays. These assumptions print into the report.
- Film resistances handled by EnergyPlus; NoMass R set to 1/U as the
  assembly approximation.

Geometry fidelity improves when IFC ingestion supplies real surfaces.
"""
from __future__ import annotations

import math
from pathlib import Path

from engine.models import Building
from engine.simulate.runner import find_energyplus, SimulationNotAvailable

def _idf_safe(text: str) -> str:
    """IDF is a comma/semicolon-delimited format; a comma, semicolon,
    or '!' inside a string field silently splits it into extra fields and
    corrupts the object (real IFC building names often contain commas).
    Replace those characters before writing any IDF string field."""
    cleaned = text.replace(",", " ").replace(";", " ").replace("!", " ")
    return " ".join(cleaned.split()) or "Building"


V0_ASSUMPTIONS = {
    "equipment_w_m2": 10.0,
    "occupancy_m2_per_person": 10.0,
    "schedule": "office 09:00-18:00 weekdays",
    "hvac": "IdealLoadsAirSystem, cooling setpoint 24C, heating 20C",
    "aspect_ratio": 1.6,
    "floor_to_floor_m": 3.5,
}

# Multi-zone (v1) simplifications, declared and printed into every report.
MULTIZONE_ASSUMPTIONS = {
    "zoning": "perimeter/core split: 4 perimeter zones (N/E/S/W, 4.5 m deep) "
              "plus 1 core zone per floor",
    "perimeter_depth_m": 4.5,
    "interzone_walls": "adiabatic (no interzone heat transfer modelled in v1)",
    "hvac": "one IdealLoadsAirSystem per zone, same setpoints as v0",
    "loads": "lighting/equipment/occupancy distributed by zone floor area",
    "windows": "WWR applied to each perimeter zone's exterior facade only",
}


def _require(value, name: str):
    if value is None:
        raise ValueError(
            f"Cannot build simulation model: '{name}' is missing. Resolve it "
            "via the NEEDS_DATA flow (entropy resolve) - the simulator never "
            "guesses envelope values."
        )
    return value


def build_idf(building: Building, out_dir: Path,
              floor_area_m2: float = 1000.0) -> Path:
    try:
        from eppy.modeleditor import IDF
    except ImportError as exc:  # pragma: no cover
        raise SimulationNotAvailable(
            "eppy not installed. Run: pip install -e '.[simulate]'"
        ) from exc

    env = building.envelope
    wall_u = _require(env.wall_u_w_m2k, "wall_u_w_m2k")
    roof_u = _require(env.roof_u_w_m2k, "roof_u_w_m2k")
    win_u = _require(env.fenestration_u_w_m2k, "fenestration_u_w_m2k")
    shgc = _require(env.fenestration_shgc, "fenestration_shgc")
    wwr = _require(env.wwr_percent, "wwr_percent") / 100.0
    lpd = (building.extras or {}).get("lpd_w_m2", 10.8)

    eplus = find_energyplus()
    IDF.setiddname(str(eplus.idd))
    idf = IDF()
    idf.new()

    ar = V0_ASSUMPTIONS["aspect_ratio"]
    h = V0_ASSUMPTIONS["floor_to_floor_m"]
    width = math.sqrt(floor_area_m2 / ar)   # y
    length = ar * width                      # x

    idf.newidfobject("VERSION", Version_Identifier="26.1")
    idf.newidfobject("BUILDING", Name=_idf_safe(building.name), Terrain="City",
                     Solar_Distribution="FullExterior")
    idf.newidfobject("GLOBALGEOMETRYRULES", Starting_Vertex_Position="UpperLeftCorner",
                     Vertex_Entry_Direction="Counterclockwise",
                     Coordinate_System="Relative")
    idf.newidfobject("SIMULATIONCONTROL", Do_Zone_Sizing_Calculation="Yes",
                     Do_System_Sizing_Calculation="No",
                     Do_Plant_Sizing_Calculation="No",
                     Run_Simulation_for_Sizing_Periods="No",
                     Run_Simulation_for_Weather_File_Run_Periods="Yes")
    idf.newidfobject("RUNPERIOD", Name="annual", Begin_Month=1,
                     Begin_Day_of_Month=1, End_Month=12, End_Day_of_Month=31)
    idf.newidfobject("TIMESTEP", Number_of_Timesteps_per_Hour=4)
    idf.newidfobject("SITE:GROUNDTEMPERATURE:BUILDINGSURFACE",
                     **{f"{m}_Ground_Temperature": 20.0 for m in
                        ["January","February","March","April","May","June","July",
                         "August","September","October","November","December"]})

    # constructions from measured values
    idf.newidfobject("MATERIAL:NOMASS", Name="WallR", Roughness="MediumRough",
                     Thermal_Resistance=max(1.0 / wall_u, 0.05),
                     Thermal_Absorptance=0.9, Solar_Absorptance=0.6)
    idf.newidfobject("MATERIAL:NOMASS", Name="RoofR", Roughness="MediumRough",
                     Thermal_Resistance=max(1.0 / roof_u, 0.05),
                     Thermal_Absorptance=0.9, Solar_Absorptance=0.6)
    idf.newidfobject("MATERIAL:NOMASS", Name="FloorR", Roughness="MediumRough",
                     Thermal_Resistance=2.0, Thermal_Absorptance=0.9,
                     Solar_Absorptance=0.6)
    for cname, mname in [("WallC","WallR"),("RoofC","RoofR"),("FloorC","FloorR")]:
        idf.newidfobject("CONSTRUCTION", Name=cname, Outside_Layer=mname)
    idf.newidfobject("WINDOWMATERIAL:SIMPLEGLAZINGSYSTEM", Name="Glz",
                     UFactor=win_u, Solar_Heat_Gain_Coefficient=shgc)
    idf.newidfobject("CONSTRUCTION", Name="WinC", Outside_Layer="Glz")

    idf.newidfobject("ZONE", Name="Z1")

    def wall(name, verts):
        o = idf.newidfobject("BUILDINGSURFACE:DETAILED", Name=name,
                             Surface_Type="Wall", Construction_Name="WallC",
                             Zone_Name="Z1", Outside_Boundary_Condition="Outdoors",
                             Sun_Exposure="SunExposed", Wind_Exposure="WindExposed")
        for i, (x, y, z) in enumerate(verts, 1):
            setattr(o, f"Vertex_{i}_Xcoordinate", x)
            setattr(o, f"Vertex_{i}_Ycoordinate", y)
            setattr(o, f"Vertex_{i}_Zcoordinate", z)
        return o

    L, W = round(length, 2), round(width, 2)
    wall("W_South", [(0,0,h),(0,0,0),(L,0,0),(L,0,h)])
    wall("W_East",  [(L,0,h),(L,0,0),(L,W,0),(L,W,h)])
    wall("W_North", [(L,W,h),(L,W,0),(0,W,0),(0,W,h)])
    wall("W_West",  [(0,W,h),(0,W,0),(0,0,0),(0,0,h)])

    roof = idf.newidfobject("BUILDINGSURFACE:DETAILED", Name="Roof",
                            Surface_Type="Roof", Construction_Name="RoofC",
                            Zone_Name="Z1", Outside_Boundary_Condition="Outdoors",
                            Sun_Exposure="SunExposed", Wind_Exposure="WindExposed")
    for i,(x,y,z) in enumerate([(L,0,h),(L,W,h),(0,W,h),(0,0,h)],1):
        setattr(roof, f"Vertex_{i}_Xcoordinate", x)
        setattr(roof, f"Vertex_{i}_Ycoordinate", y)
        setattr(roof, f"Vertex_{i}_Zcoordinate", z)
    floor = idf.newidfobject("BUILDINGSURFACE:DETAILED", Name="Floor",
                             Surface_Type="Floor", Construction_Name="FloorC",
                             Zone_Name="Z1", Outside_Boundary_Condition="Ground",
                             Sun_Exposure="NoSun", Wind_Exposure="NoWind")
    for i,(x,y,z) in enumerate([(0,0,0),(0,W,0),(L,W,0),(L,0,0)],1):
        setattr(floor, f"Vertex_{i}_Xcoordinate", x)
        setattr(floor, f"Vertex_{i}_Ycoordinate", y)
        setattr(floor, f"Vertex_{i}_Zcoordinate", z)

    # windows: centered strip per facade at WWR
    for fname, (x1, y1, x2, y2), flen in [
        ("Win_S", (0,0,L,0), L), ("Win_N", (L,W,0,W), L),
        ("Win_E", (L,0,L,W), W), ("Win_W", (0,W,0,0), W),
    ]:
        wa = flen * h            # facade area
        target = wa * wwr
        wh = min(h - 1.0, 2.0)   # window height cap 2 m, sill margins
        wl = min(target / wh, flen - 0.4)
        if wl <= 0.1:
            continue
        sill = 0.9
        # place strip along the facade direction
        import numpy as _np  # eppy pulls numpy anyway
        sx, sy = x1, y1
        dx, dy = (x2 - x1) / flen, (y2 - y1) / flen
        off = (flen - wl) / 2
        ax, ay = sx + dx * off, sy + dy * off
        bx, by = ax + dx * wl, ay + dy * wl
        w = idf.newidfobject("FENESTRATIONSURFACE:DETAILED", Name=fname,
                             Surface_Type="Window", Construction_Name="WinC",
                             Building_Surface_Name={"Win_S":"W_South","Win_N":"W_North",
                                                    "Win_E":"W_East","Win_W":"W_West"}[fname])
        verts = [(ax,ay,sill+wh),(ax,ay,sill),(bx,by,sill),(bx,by,sill+wh)]
        for i,(x,y,z) in enumerate(verts,1):
            setattr(w, f"Vertex_{i}_Xcoordinate", round(x,2))
            setattr(w, f"Vertex_{i}_Ycoordinate", round(y,2))
            setattr(w, f"Vertex_{i}_Zcoordinate", round(z,2))

    # schedules
    idf.newidfobject("SCHEDULETYPELIMITS", Name="Frac", Lower_Limit_Value=0,
                     Upper_Limit_Value=1, Numeric_Type="Continuous")
    idf.newidfobject("SCHEDULE:COMPACT", Name="OfficeOcc",
                     Schedule_Type_Limits_Name="Frac",
                     Field_1="Through: 12/31", Field_2="For: Weekdays",
                     Field_3="Until: 09:00", Field_4="0.05",
                     Field_5="Until: 18:00", Field_6="0.9",
                     Field_7="Until: 24:00", Field_8="0.05",
                     Field_9="For: AllOtherDays", Field_10="Until: 24:00",
                     Field_11="0.05")
    idf.newidfobject("SCHEDULE:COMPACT", Name="AlwaysOn",
                     Schedule_Type_Limits_Name="Frac",
                     Field_1="Through: 12/31", Field_2="For: AllDays",
                     Field_3="Until: 24:00", Field_4="1.0")

    area = floor_area_m2
    idf.newidfobject("PEOPLE", Name="People", Zone_or_ZoneList_or_Space_or_SpaceList_Name="Z1",
                     Number_of_People_Schedule_Name="OfficeOcc",
                     Number_of_People_Calculation_Method="People",
                     Number_of_People=area / V0_ASSUMPTIONS["occupancy_m2_per_person"],
                     Activity_Level_Schedule_Name="AlwaysOn")
    # Activity level needs its own schedule with W/person limits
    idf.newidfobject("SCHEDULETYPELIMITS", Name="Act", Lower_Limit_Value=0,
                     Upper_Limit_Value=300, Numeric_Type="Continuous")
    idf.newidfobject("SCHEDULE:COMPACT", Name="ActLvl",
                     Schedule_Type_Limits_Name="Act",
                     Field_1="Through: 12/31", Field_2="For: AllDays",
                     Field_3="Until: 24:00", Field_4="120")
    people = idf.idfobjects["PEOPLE"][0]
    people.Activity_Level_Schedule_Name = "ActLvl"

    idf.newidfobject("LIGHTS", Name="Lights", Zone_or_ZoneList_or_Space_or_SpaceList_Name="Z1",
                     Schedule_Name="OfficeOcc", Design_Level_Calculation_Method="Watts/Area",
                     Watts_per_Floor_Area=lpd)
    idf.newidfobject("ELECTRICEQUIPMENT", Name="Equip",
                     Zone_or_ZoneList_or_Space_or_SpaceList_Name="Z1",
                     Schedule_Name="OfficeOcc",
                     Design_Level_Calculation_Method="Watts/Area",
                     Watts_per_Floor_Area=V0_ASSUMPTIONS["equipment_w_m2"])

    # ideal loads HVAC via template (expanded by -x at run time)
    idf.newidfobject("HVACTEMPLATE:THERMOSTAT", Name="Tstat",
                     Constant_Heating_Setpoint=20.0,
                     Constant_Cooling_Setpoint=24.0)
    idf.newidfobject("HVACTEMPLATE:ZONE:IDEALLOADSAIRSYSTEM", Zone_Name="Z1",
                     Template_Thermostat_Name="Tstat")

    idf.newidfobject("OUTPUT:METER", Key_Name="Electricity:Facility",
                     Reporting_Frequency="Hourly")
    idf.newidfobject("OUTPUT:METER", Key_Name="NaturalGas:Facility",
                     Reporting_Frequency="Hourly")
    idf.newidfobject("OUTPUT:METER", Key_Name="DistrictCooling:Facility",
                     Reporting_Frequency="Hourly")
    idf.newidfobject("OUTPUT:METER", Key_Name="DistrictHeatingWater:Facility",
                     Reporting_Frequency="Hourly")

    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{_idf_safe(building.name).lower().replace(' ', '-')}.idf"
    idf.saveas(str(path))
    return path


def build_idf_multizone(building: Building, out_dir: Path,
                        floor_area_m2: float = 1000.0) -> Path:
    """Perimeter/core multi-zone model (v1).

    Five zones: N/E/S/W perimeter (MULTIZONE_ASSUMPTIONS['perimeter_depth_m']
    deep) plus a core. Interzone partitions are adiabatic in v1 - stated in
    MULTIZONE_ASSUMPTIONS and printed into the report. Envelope values come
    from the building's MEASURED parameters exactly as in the single-zone
    builder; nothing is guessed.
    """
    try:
        from eppy.modeleditor import IDF
    except ImportError as exc:  # pragma: no cover
        raise SimulationNotAvailable(
            "eppy not installed. Run: pip install -e '.[simulate]'"
        ) from exc

    env = building.envelope
    wall_u = _require(env.wall_u_w_m2k, "wall_u_w_m2k")
    roof_u = _require(env.roof_u_w_m2k, "roof_u_w_m2k")
    win_u = _require(env.fenestration_u_w_m2k, "fenestration_u_w_m2k")
    shgc = _require(env.fenestration_shgc, "fenestration_shgc")
    wwr = _require(env.wwr_percent, "wwr_percent") / 100.0
    lpd = (building.extras or {}).get("lpd_w_m2", 10.8)

    d = float(MULTIZONE_ASSUMPTIONS["perimeter_depth_m"])
    ar = V0_ASSUMPTIONS["aspect_ratio"]
    h = V0_ASSUMPTIONS["floor_to_floor_m"]
    W = math.sqrt(floor_area_m2 / ar)
    L = ar * W
    if L <= 2 * d + 1 or W <= 2 * d + 1:
        raise ValueError(
            f"Floor plate {L:.1f}x{W:.1f} m is too small for a "
            f"{d} m perimeter/core split. Use build_idf() (single zone) "
            "for small plates rather than forcing a multi-zone model."
        )

    eplus = find_energyplus()
    IDF.setiddname(str(eplus.idd))
    idf = IDF()
    idf.new()

    idf.newidfobject("VERSION", Version_Identifier="26.1")
    idf.newidfobject("BUILDING", Name=_idf_safe(building.name), Terrain="City",
                     Solar_Distribution="FullExterior")
    idf.newidfobject("GLOBALGEOMETRYRULES",
                     Starting_Vertex_Position="UpperLeftCorner",
                     Vertex_Entry_Direction="Counterclockwise",
                     Coordinate_System="Relative")
    idf.newidfobject("SIMULATIONCONTROL", Do_Zone_Sizing_Calculation="Yes",
                     Do_System_Sizing_Calculation="No",
                     Do_Plant_Sizing_Calculation="No",
                     Run_Simulation_for_Sizing_Periods="No",
                     Run_Simulation_for_Weather_File_Run_Periods="Yes")
    idf.newidfobject("RUNPERIOD", Name="annual", Begin_Month=1,
                     Begin_Day_of_Month=1, End_Month=12, End_Day_of_Month=31)
    idf.newidfobject("TIMESTEP", Number_of_Timesteps_per_Hour=4)
    idf.newidfobject("SITE:GROUNDTEMPERATURE:BUILDINGSURFACE",
                     **{f"{m}_Ground_Temperature": 20.0 for m in
                        ["January", "February", "March", "April", "May", "June",
                         "July", "August", "September", "October", "November",
                         "December"]})

    idf.newidfobject("MATERIAL:NOMASS", Name="WallR", Roughness="MediumRough",
                     Thermal_Resistance=max(1.0 / wall_u, 0.05),
                     Thermal_Absorptance=0.9, Solar_Absorptance=0.6)
    idf.newidfobject("MATERIAL:NOMASS", Name="RoofR", Roughness="MediumRough",
                     Thermal_Resistance=max(1.0 / roof_u, 0.05),
                     Thermal_Absorptance=0.9, Solar_Absorptance=0.6)
    idf.newidfobject("MATERIAL:NOMASS", Name="FloorR", Roughness="MediumRough",
                     Thermal_Resistance=2.0, Thermal_Absorptance=0.9,
                     Solar_Absorptance=0.6)
    idf.newidfobject("MATERIAL:NOMASS", Name="PartR", Roughness="MediumRough",
                     Thermal_Resistance=0.5, Thermal_Absorptance=0.9,
                     Solar_Absorptance=0.5)
    for cname, mname in [("WallC", "WallR"), ("RoofC", "RoofR"),
                         ("FloorC", "FloorR"), ("PartC", "PartR")]:
        idf.newidfobject("CONSTRUCTION", Name=cname, Outside_Layer=mname)
    idf.newidfobject("WINDOWMATERIAL:SIMPLEGLAZINGSYSTEM", Name="Glz",
                     UFactor=win_u, Solar_Heat_Gain_Coefficient=shgc)
    idf.newidfobject("CONSTRUCTION", Name="WinC", Outside_Layer="Glz")

    # zone footprints: (name, x0, y0, x1, y1, exterior facade or None)
    zones = [
        ("Z_South", 0.0, 0.0, L, d, "S"),
        ("Z_North", 0.0, W - d, L, W, "N"),
        ("Z_West", 0.0, d, d, W - d, "W"),
        ("Z_East", L - d, d, L, W - d, "E"),
        ("Z_Core", d, d, L - d, W - d, None),
    ]

    def surf(kind, name, zone, verts, construction, boundary, sun, wind):
        o = idf.newidfobject("BUILDINGSURFACE:DETAILED", Name=name,
                             Surface_Type=kind, Construction_Name=construction,
                             Zone_Name=zone, Outside_Boundary_Condition=boundary,
                             Sun_Exposure=sun, Wind_Exposure=wind)
        for i, (x, y, z) in enumerate(verts, 1):
            setattr(o, f"Vertex_{i}_Xcoordinate", round(x, 3))
            setattr(o, f"Vertex_{i}_Ycoordinate", round(y, 3))
            setattr(o, f"Vertex_{i}_Zcoordinate", round(z, 3))
        return o

    total_area = 0.0
    zone_areas: dict[str, float] = {}
    for zname, x0, y0, x1, y1, facade in zones:
        idf.newidfobject("ZONE", Name=zname)
        za = (x1 - x0) * (y1 - y0)
        zone_areas[zname] = za
        total_area += za
        # floor + roof
        surf("Floor", f"{zname}_Flr", zname,
             [(x0, y0, 0), (x0, y1, 0), (x1, y1, 0), (x1, y0, 0)],
             "FloorC", "Ground", "NoSun", "NoWind")
        surf("Roof", f"{zname}_Roof", zname,
             [(x1, y0, h), (x1, y1, h), (x0, y1, h), (x0, y0, h)],
             "RoofC", "Outdoors", "SunExposed", "WindExposed")
        # four vertical faces; exterior only on the zone's own facade
        faces = {
            "S": [(x0, y0, h), (x0, y0, 0), (x1, y0, 0), (x1, y0, h)],
            "E": [(x1, y0, h), (x1, y0, 0), (x1, y1, 0), (x1, y1, h)],
            "N": [(x1, y1, h), (x1, y1, 0), (x0, y1, 0), (x0, y1, h)],
            "W": [(x0, y1, h), (x0, y1, 0), (x0, y0, 0), (x0, y0, h)],
        }
        for fkey, verts in faces.items():
            exterior = (fkey == facade)
            surf("Wall", f"{zname}_W{fkey}", zname, verts,
                 "WallC" if exterior else "PartC",
                 "Outdoors" if exterior else "Adiabatic",
                 "SunExposed" if exterior else "NoSun",
                 "WindExposed" if exterior else "NoWind")
            if exterior and wwr > 0:
                flen = math.dist(verts[1][:2], verts[2][:2])
                wh = min(h - 1.0, 2.0)
                wl = min(flen * h * wwr / wh, flen - 0.4)
                if wl > 0.1:
                    sill = 0.9
                    (ax0, ay0), (ax1, ay1) = verts[1][:2], verts[2][:2]
                    dx, dy = (ax1 - ax0) / flen, (ay1 - ay0) / flen
                    off = (flen - wl) / 2
                    ax, ay = ax0 + dx * off, ay0 + dy * off
                    bx, by = ax + dx * wl, ay + dy * wl
                    win = idf.newidfobject(
                        "FENESTRATIONSURFACE:DETAILED",
                        Name=f"{zname}_Win{fkey}", Surface_Type="Window",
                        Construction_Name="WinC",
                        Building_Surface_Name=f"{zname}_W{fkey}")
                    for i, (x, y, z) in enumerate(
                            [(ax, ay, sill + wh), (ax, ay, sill),
                             (bx, by, sill), (bx, by, sill + wh)], 1):
                        setattr(win, f"Vertex_{i}_Xcoordinate", round(x, 3))
                        setattr(win, f"Vertex_{i}_Ycoordinate", round(y, 3))
                        setattr(win, f"Vertex_{i}_Zcoordinate", round(z, 3))

    idf.newidfobject("SCHEDULETYPELIMITS", Name="Frac", Lower_Limit_Value=0,
                     Upper_Limit_Value=1, Numeric_Type="Continuous")
    idf.newidfobject("SCHEDULETYPELIMITS", Name="Act", Lower_Limit_Value=0,
                     Upper_Limit_Value=300, Numeric_Type="Continuous")
    idf.newidfobject("SCHEDULE:COMPACT", Name="OfficeOcc",
                     Schedule_Type_Limits_Name="Frac",
                     Field_1="Through: 12/31", Field_2="For: Weekdays",
                     Field_3="Until: 09:00", Field_4="0.05",
                     Field_5="Until: 18:00", Field_6="0.9",
                     Field_7="Until: 24:00", Field_8="0.05",
                     Field_9="For: AllOtherDays", Field_10="Until: 24:00",
                     Field_11="0.05")
    idf.newidfobject("SCHEDULE:COMPACT", Name="ActLvl",
                     Schedule_Type_Limits_Name="Act",
                     Field_1="Through: 12/31", Field_2="For: AllDays",
                     Field_3="Until: 24:00", Field_4="120")

    idf.newidfobject("HVACTEMPLATE:THERMOSTAT", Name="Tstat",
                     Constant_Heating_Setpoint=20.0,
                     Constant_Cooling_Setpoint=24.0)

    for zname, za in zone_areas.items():
        idf.newidfobject("PEOPLE", Name=f"{zname}_People",
                         Zone_or_ZoneList_or_Space_or_SpaceList_Name=zname,
                         Number_of_People_Schedule_Name="OfficeOcc",
                         Number_of_People_Calculation_Method="People",
                         Number_of_People=za / V0_ASSUMPTIONS["occupancy_m2_per_person"],
                         Activity_Level_Schedule_Name="ActLvl")
        idf.newidfobject("LIGHTS", Name=f"{zname}_Lights",
                         Zone_or_ZoneList_or_Space_or_SpaceList_Name=zname,
                         Schedule_Name="OfficeOcc",
                         Design_Level_Calculation_Method="Watts/Area",
                         Watts_per_Floor_Area=lpd)
        idf.newidfobject("ELECTRICEQUIPMENT", Name=f"{zname}_Equip",
                         Zone_or_ZoneList_or_Space_or_SpaceList_Name=zname,
                         Schedule_Name="OfficeOcc",
                         Design_Level_Calculation_Method="Watts/Area",
                         Watts_per_Floor_Area=V0_ASSUMPTIONS["equipment_w_m2"])
        idf.newidfobject("HVACTEMPLATE:ZONE:IDEALLOADSAIRSYSTEM",
                         Zone_Name=zname, Template_Thermostat_Name="Tstat")

    for meter in ["Electricity:Facility", "NaturalGas:Facility",
                  "DistrictCooling:Facility", "DistrictHeatingWater:Facility"]:
        idf.newidfobject("OUTPUT:METER", Key_Name=meter,
                         Reporting_Frequency="Hourly")

    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{_idf_safe(building.name).lower().replace(' ', '-')}-multizone.idf"
    idf.saveas(str(path))
    return path
