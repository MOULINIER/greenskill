package surf

type forecast struct {
	spotCode string
	swellCM  int
}

func pinnedSwell(forecasts []forecast, pinnedSpots map[string]struct{}) int {
	total := 0
	for _, forecast := range forecasts {
		if _, pinned := pinnedSpots[forecast.spotCode]; pinned {
			total += forecast.swellCM
		}
	}
	return total
}
