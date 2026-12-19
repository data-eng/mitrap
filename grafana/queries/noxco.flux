agrw = if uint(v: $__interval) < uint(v: 1h) then 1h else $__interval 
// min interval depends on data, for some sources is 10min

from(bucket: "${bucket}")
    |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
    |> filter(fn: (r) => r._measurement == "noxco" and r.installation == "${Station}")
    |> sort(columns: ["_time"])
    |> keep(columns: ["_time","_field","_value"])
    |> aggregateWindow(every:agrw, fn:mean)

