# Faux positifs et faux négatifs de greenscan

## FN GS604 · bad · cases/typescript/GS604-gallery-layout-model/bad.ts:39

       37       const tile = { exhibitId: exhibit.id, columns: exhibit.columns };
       38       layout.mount(tile);
       39 >     total += layout.width(tile);
       40     }
       41     return total;

## FN GS408 · app · apps/explorateur/src/mission.py:71

       69               if readings:
       70                   for reading in readings:
       71 >                     self.transmit(reading)
       72                   latest = {row.sensor: row.value for row in frame}
       73                   self.store.record(readings, incidents, latest)

## FN GS403 · app · apps/explorateur/src/mission.py:45

       43   
       44       def weather(self):
       45 >         return self.contact(self.weather_client, f"/forecast?hour={self.minute // 60}")
       46   
       47       def transmit(self, reading):

## FN GS301 · app · apps/explorateur/src/mission.py:79

       77   
       78       def telemetry(self):
       79 >         readings = self.store.history()
       80           stats = {}
       81           for sensor in SENSORS:

## FN GS507 · app · apps/explorateur/src/store.py:59

       57       @contextmanager
       58       def session(self):
       59 >         with closing(open_database(self.path, self.metrics)) as db, db:
       60               yield db
       61   

## FN GS405 · app · apps/explorateur/src/static/dashboard.js:269

      267   loadTasks().catch((error) => { byId("task-status").textContent = error.message; });
      268   refreshDashboard();
      269 > setInterval(refreshDashboard, 500);

## FN GS503 · app · apps/musee/src/museum.js:61

       59     function popular() {
       60       const scores = new Map();
       61 >     const ballot = rankingInput.all();
       62       for (const { exhibit_id, rating } of ballot) {
       63         scores.set(exhibit_id, (scores.get(exhibit_id) ?? 0) + rating);

## FN GS901 · app · apps/musee/src/museum.js:83

       81       const stops = [];
       82       for (const exhibit of entries) {
       83 >       const [narrative] = await askGuide([exhibitBrief(exhibit)]);
       84         stops.push({ id: exhibit.id, title: exhibit.title, narrative });
       85       }

## FN GS902 · app · apps/musee/src/museum.js:72

       70       const exhibit = exhibitById.get(id);
       71       if (!exhibit) return null;
       72 >     const [narrative] = await askGuide([exhibitBrief(exhibit)]);
       73       return { ...exhibit, tags: tagsFor(id), reviews: exhibitReviews.all(id), narrative };
       74     }

## FN GS407 · app · apps/musee/src/server.js:38

       36   function send(response, status, type, body, measured = true) {
       37     const payload = Buffer.isBuffer(body) ? body : Buffer.from(body);
       38 >   response.writeHead(status, { 'Content-Type': type, 'Content-Length': payload.length });
       39     if (measured) trackResponse(payload.length);
       40     response.end(payload);

## FN GS201 · app · apps/surf/src/SessionExport.cs:21

       19           var sessions = await db.Sessions.AsNoTracking().Include(session => session.Surfer)
       20               .Where(session => session.Date >= start && session.Date <= end)
       21 >             .OrderBy(session => session.Id).ToListAsync(ct);
       22   
       23           var csv = Header;

## FN GS511 · app · apps/surf/src/SurfEndpoints.cs:89

       87           var spots = await db.Spots.AsNoTracking().OrderBy(spot => spot.Id).ToListAsync(ct);
       88           var sessions = await db.Sessions.AsNoTracking().ToListAsync(ct);
       89 >         var period = sessions.Where(session => session.Date >= start && session.Date <= end).ToArray();
       90           var rows = new List<object>(spots.Count);
       91           foreach (var spot in spots)

## FN GS511 · app · apps/surf/src/SurfEndpoints.cs:23

       21   
       22       private static Task<List<Spot>> ListSpots(SurfDb db, CancellationToken ct) =>
       23 >         db.Spots.OrderBy(spot => spot.Id).ToListAsync(ct);
       24   
       25       private static async Task<List<Forecast>> ListForecasts(SurfDb db, ForecastSource source, CancellationToken ct)

## FN GS403 · app · apps/surf/src/SurfEndpoints.cs:28

       26       {
       27           var spotIds = await db.Spots.OrderBy(spot => spot.Id).Select(spot => spot.Id).ToArrayAsync(ct);
       28 >         var hour = source.Hour;
       29           var forecasts = new List<Forecast>(spotIds.Length);
       30           foreach (var spotId in spotIds)

## FN GS505 · app · apps/surf/src/SurfEndpoints.cs:43

       41           var sessions = await db.Sessions.AsNoTracking().Include(session => session.Surfer)
       42               .Where(session => before == null || session.Id < before)
       43 >             .OrderByDescending(session => session.Id).ToListAsync(ct);
       44           var items = sessions.Select(session => new
       45           {
