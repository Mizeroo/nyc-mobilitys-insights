"""Parameterized SQL analytics for the dashboard."""
from .db import get_connection

def _where(filters):
    clauses=[]; params=[]
    fields={"start_date":("pickup_date >= ?",str),"end_date":("pickup_date <= ?",str),"vendor_id":("vendor_id = ?",int),"min_distance":("trip_distance_km >= ?",float),"max_distance":("trip_distance_km <= ?",float),"min_duration":("trip_duration_seconds >= ?",int),"max_duration":("trip_duration_seconds <= ?",int),"passenger_count":("passenger_count = ?",int)}
    for key,(sql,cast) in fields.items():
        value=(filters or {}).get(key)
        if value not in (None, ""):
            try: params.append(cast(value))
            except (TypeError,ValueError): raise ValueError(f"Invalid value for {key}")
            clauses.append(sql)
    return (" WHERE "+" AND ".join(clauses) if clauses else "",params)

def overview(filters=None):
    where,p=_where(filters)
    with get_connection() as c:
        r=c.execute(f"SELECT COUNT(*) trips,ROUND(AVG(trip_duration_seconds)/60.0,2) avg_duration_min,ROUND(AVG(trip_distance_km),2) avg_distance_km,ROUND(AVG(average_speed_kmh),2) avg_speed_kmh,ROUND(AVG(passenger_count),2) avg_passengers,ROUND(SUM(trip_distance_km),2) total_distance_km FROM trips{where}",p).fetchone()
    return dict(r)
def hourly(filters=None):
    w,p=_where(filters)
    with get_connection() as c: rows=c.execute(f"SELECT pickup_hour hour,COUNT(*) trips FROM trips{w} GROUP BY pickup_hour ORDER BY pickup_hour",p).fetchall()
    return [dict(x) for x in rows]
def daily(filters=None):
    w,p=_where(filters)
    with get_connection() as c: rows=c.execute(f"SELECT pickup_weekday weekday,COUNT(*) trips FROM trips{w} GROUP BY pickup_weekday ORDER BY pickup_weekday",p).fetchall()
    return [dict(x) for x in rows]
def monthly(filters=None):
    w,p=_where(filters)
    with get_connection() as c: rows=c.execute(f"SELECT substr(pickup_date,1,7) month,COUNT(*) trips,ROUND(AVG(trip_duration_seconds)/60.0,2) avg_duration_min FROM trips{w} GROUP BY month ORDER BY month",p).fetchall()
    return [dict(x) for x in rows]
def vendors(filters=None):
    w,p=_where(filters)
    w=w.replace("vendor_id = ?","t.vendor_id = ?")
    with get_connection() as c: rows=c.execute(f"SELECT t.vendor_id,v.vendor_name,COUNT(*) trips,ROUND(AVG(t.trip_duration_seconds)/60.0,2) avg_duration_min,ROUND(AVG(t.trip_distance_km),2) avg_distance_km FROM trips t JOIN vendors v ON v.vendor_id=t.vendor_id{w} GROUP BY t.vendor_id,v.vendor_name ORDER BY trips DESC",p).fetchall()
    return [dict(x) for x in rows]
def hotspots(filters=None,limit=15):
    w,p=_where(filters); limit=max(1,min(int(limit),50))
    with get_connection() as c: rows=c.execute(f"SELECT ROUND(pickup_latitude,2) latitude,ROUND(pickup_longitude,2) longitude,COUNT(*) trips FROM trips{w} GROUP BY ROUND(pickup_latitude,2),ROUND(pickup_longitude,2) ORDER BY trips DESC LIMIT ?",p+[limit]).fetchall()
    return [dict(x) for x in rows]
def trip_list(filters=None,page=1,per_page=25,sort="pickup_datetime",direction="desc"):
    w,p=_where(filters); allowed={"pickup_datetime","trip_duration_seconds","trip_distance_km","average_speed_kmh","passenger_count"}
    if sort not in allowed: sort="pickup_datetime"
    direction="ASC" if str(direction).lower()=="asc" else "DESC"
    page=max(1,int(page)); per_page=max(1,min(int(per_page),100))
    with get_connection() as c:
        total=c.execute(f"SELECT COUNT(*) FROM trips{w}",p).fetchone()[0]
        rows=c.execute(f"SELECT trip_id,vendor_id,pickup_datetime,dropoff_datetime,passenger_count,trip_duration_seconds,trip_distance_km,average_speed_kmh,pickup_latitude,pickup_longitude,dropoff_latitude,dropoff_longitude FROM trips{w} ORDER BY {sort} {direction} LIMIT ? OFFSET ?",p+[per_page,(page-1)*per_page]).fetchall()
    return {"items":[dict(x) for x in rows],"page":page,"per_page":per_page,"total":total,"pages":(total+per_page-1)//per_page}
