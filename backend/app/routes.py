"""HTTP API routes."""
from flask import Blueprint,jsonify,request
from . import analytics
api=Blueprint("api",__name__,url_prefix="/api")
FILTERS=("start_date","end_date","vendor_id","min_distance","max_distance","min_duration","max_duration","passenger_count")
def get_filters(): return {k:request.args.get(k) for k in FILTERS if request.args.get(k) not in (None,"")}
@api.get("/health")
def health(): return jsonify({"status":"ok","service":"NYC Mobility Insights API"})
@api.get("/overview")
def get_overview():
    try:return jsonify(analytics.overview(get_filters()))
    except ValueError as e:return jsonify({"error":str(e)}),400
@api.get("/trends/hourly")
def get_hourly(): return jsonify(analytics.hourly(get_filters()))
@api.get("/trends/weekday")
def get_weekday(): return jsonify(analytics.daily(get_filters()))
@api.get("/trends/monthly")
def get_monthly(): return jsonify(analytics.monthly(get_filters()))
@api.get("/vendors")
def get_vendors(): return jsonify(analytics.vendors(get_filters()))
@api.get("/hotspots")
def get_hotspots():
    try:return jsonify(analytics.hotspots(get_filters(),request.args.get("limit",15)))
    except (ValueError,TypeError):return jsonify({"error":"limit must be an integer"}),400
@api.get("/trips")
def get_trips():
    try:return jsonify(analytics.trip_list(get_filters(),request.args.get("page",1),request.args.get("per_page",25),request.args.get("sort","pickup_datetime"),request.args.get("direction","desc")))
    except (ValueError,TypeError):return jsonify({"error":"Invalid pagination or filter value"}),400
