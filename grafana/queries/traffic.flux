agrw = if uint(v: $__interval) < uint(v: 1m) then 1m else $__interval 

from(bucket: "${bucket}")
    |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
    |> filter(fn: (r) => r._measurement == "traffic" and r.installation == "${Station}")
    |> filter(fn: (r) => r._field != "total")
    |> aggregateWindow(every: agrw, fn:mean)
  

