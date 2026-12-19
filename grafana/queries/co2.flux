agrw = if uint(v: $__interval) < uint(v: 1m) then 1m else $__interval 

from(bucket: "${bucket}")
    |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
    |> filter(fn: (r) => r._measurement == "value" and r.installation == "${Station}" and r._field == "co2")
    |> filter(fn: (r) => r._value > 50)
    |> aggregateWindow(every: agrw, fn:mean)
    |> keep(columns:["_time","_field","_value"])

