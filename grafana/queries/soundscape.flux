agrw = if uint(v: $__interval) < uint(v: 1h) then 1h else $__interval 

from(bucket: "${bucket}")
    |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
    |> filter(fn: (r) => r._measurement == "soundscape" and r.installation == "${Station}")
    |> aggregateWindow(every: agrw, fn:mean)
  

