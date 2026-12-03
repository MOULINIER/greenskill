# Règles GreenSkill · idle

<!-- Généré par tools/build_kb.py depuis kb/rules/. -->

## GS701

**Attente active sur une condition**

idle · major · static · Un cœur potentiellement saturé pendant l’attente

**Pourquoi** - Une boucle qui vérifie sans bloquer empêche le cœur de rester inactif et concurrence du travail utile. Une attente de 5 s peut consommer 5 s de CPU sur un cœur.

**Correction** - Attendre un événement, une condition, un canal ou une promesse et conserver timeout et annulation. Sous verrou de condition, revérifier le prédicat après un réveil.

**Quand conserver le code** - Un spin borné de quelques cycles dans une primitive de synchronisation bas niveau peut éviter un changement de contexte. Le coût dépend de la contention.

**Cas de référence**

- [cpp/GS701-instrument-ready](../../../../../dataset/cases/cpp/GS701-instrument-ready)
- [python/GS701-spin-polling](../../../../../dataset/cases/python/GS701-spin-polling)

**c · Threads C11, start_worker lance le producteur qui écrit ready et, dans la variante corrigée, signale cv sous verrou**

Avant

```c
void wait_ready(void) {
    atomic_bool ready = false;
    start_worker(&ready);
    while (!atomic_load(&ready)) {}
}
```

Après

```c
void wait_ready(void) {
    atomic_bool ready = false;
    start_worker_with_event(&ready, &lock, &cv);
    mtx_lock(&lock);
    while (!atomic_load(&ready)) cnd_wait(&cv, &lock);
    mtx_unlock(&lock);
}
```

**cpp · C++20, le producteur écrit true dans ready puis appelle ready.notify_one()**

Avant

```cpp
void wait_ready(std::atomic<bool>& ready) {
    while (!ready.load(std::memory_order_acquire)) {}
}
```

Après

```cpp
void wait_ready(std::atomic<bool>& ready) {
    ready.wait(false, std::memory_order_acquire);
}
```

**csharp · ManualResetEventSlim, attente bloquante**

Avant

```csharp
while (!ready.IsSet) Thread.SpinWait(32);
```

Après

```csharp
ready.Wait(ct);
```

**go · Canal fermé par le producteur**

Avant

```go
for !ready.Load() {}
```

Après

```go
<-readyCh
```

**java · CountDownLatch**

Avant

```java
while (latch.getCount() > 0) Thread.onSpinWait();
```

Après

```java
latch.await();
```

**javascript · Promesse résolue par le producteur**

Avant

```javascript
while (!ready()) { /* attente */ }
```

Après

```javascript
await readyPromise;
```

**php · Adapter à une file avec lecture bloquante**

Avant

```php
while (!$job->isReady()) {}
```

Après

```php
$result = $queue->reserve($timeout);
```

**python · threading.Event**

Avant

```python
while not ready.is_set():
    pass
```

Après

```python
ready.wait()
```

**rust · Condvar, le producteur écrit sous verrou puis notifie**

Avant

```rust
while !ready.load(Ordering::Acquire) { std::hint::spin_loop(); }
```

Après

```rust
let guard = mutex.lock()?;
let _guard = event.wait_while(guard, |ready| !*ready)?;
```

**typescript · Promesse résolue par le producteur**

Avant

```typescript
while (!ready()) { /* attente */ }
```

Après

```typescript
const result: Result = await readyPromise;
```

## GS702

**Intervalle actif sans nettoyage ou hors visibilité**

idle · major · heuristic · À 1 Hz, 3 600 réveils supprimables par heure masquée

**Pourquoi** - Un timer retient son callback et peut réveiller CPU et réseau. Plusieurs montages SPA sans nettoyage multiplient les timers et leurs effets.

**Correction** - Démarrer sur visibilité ou montage, arrêter sur masquage et démontage et annuler l’E/S en cours si elle n’est plus utile. Préférer un événement si la donnée change rarement.

**Quand conserver le code** - Une tâche de fond explicite peut rester requise. Les navigateurs brident certains timers masqués, avec des règles variables et un effet incomplet.

**Références** - creedengo `GCI536` · 115 BP (RWEB) `RWEB_0047`

**Cas de référence**

- [javascript/GS702-hidden-tab-polling](../../../../../dataset/cases/javascript/GS702-hidden-tab-polling)

**javascript**

Avant

```javascript
const timer = setInterval(refresh, 1000);
```

Après

```javascript
let timer;
function sync() {
  clearInterval(timer);
  if (!document.hidden) timer = setInterval(refresh, 1000);
}
document.addEventListener('visibilitychange', sync);
sync();
return () => {
  clearInterval(timer);
  document.removeEventListener('visibilitychange', sync);
};
```

**typescript · React, cleanup à chaque changement et démontage**

Avant

```typescript
useEffect(() => { window.setInterval(refresh, 1000); }, [refresh]);
```

Après

```typescript
useEffect(() => {
  const timer = window.setInterval(refresh, 1000);
  return () => window.clearInterval(timer);
}, [refresh]);
```

## GS703

**Création d’un thread par tâche**

idle · major · heuristic · Threads simultanés O(tâches) → O(workers)

**Pourquoi** - Un thread système réserve une pile et ajoute ordonnancement et changements de contexte. Une rafale de 1 000 tâches peut créer 1 000 piles et saturer la machine.

**Correction** - Choisir un pool et une file bornés, fixer la capacité selon CPU ou dépendance aval, propager les erreurs et définir la stratégie de saturation.

**Quand conserver le code** - Les threads virtuels Java et tâches async sont plus légers, mais l’accès aux ressources aval doit rester borné. Une tâche isolée qui doit vivre longtemps peut avoir un thread dédié.

**csharp · Tâches CPU, utiliser Parallel.ForEachAsync pour les E/S**

Avant

```csharp
foreach (var row in rows) new Thread(() => Process(row)).Start();
```

Après

```csharp
Parallel.ForEach(rows, new ParallelOptions { MaxDegreeOfParallelism = 4 }, Process);
```

**java · Java 21, exécution appelant en cas de saturation**

Avant

```java
for (var row : rows) new Thread(() -> process(row)).start();
```

Après

```java
try (var pool = new ThreadPoolExecutor(4, 4, 0, TimeUnit.SECONDS,
        new ArrayBlockingQueue<>(64), new ThreadPoolExecutor.CallerRunsPolicy())) {
    for (var row : rows) pool.execute(() -> process(row));
}
```

**python · Python 3.14, pour tâches d’E/S**

Avant

```python
threads = [Thread(target=process, args=(row,)) for row in rows]
for thread in threads: thread.start()
for thread in threads: thread.join()
```

Après

```python
with ThreadPoolExecutor(max_workers=8) as pool:
    for _ in pool.map(process, rows, buffersize=16):
        pass
```

## GS704

**Capteurs actifs en continu ou précision excessive**

idle · major · heuristic · Durée active continue → durée des actions utiles

**Pourquoi** - La haute précision peut activer GNSS et d’autres capteurs, réveiller le SoC et consommer même quand aucun nouvel affichage ne dépend d’une position.

**Correction** - Demander une mesure ponctuelle ou réutiliser une mesure assez récente. En suivi, limiter précision et durée et arrêter via `clearWatch` ou nettoyage d’événements.

**Quand conserver le code** - Une navigation active ou une mesure terrain demandant la précision peut nécessiter un suivi continu. Donner un contrôle d’arrêt et préciser la durée utile.

**Références** - RGESN 2024 `6.6`

**Cas de référence**

- [javascript/GS704-surf-position](../../../../../dataset/cases/javascript/GS704-surf-position)

**javascript · Position ponctuelle**

Avant

```javascript
navigator.geolocation.watchPosition(update, onError, { enableHighAccuracy: true });
```

Après

```javascript
navigator.geolocation.getCurrentPosition(update, onError, {
  enableHighAccuracy: false, maximumAge: 60_000, timeout: 5000
});
```

**typescript · Service actif seulement pendant l’écran de suivi**

Avant

```typescript
navigator.geolocation.watchPosition(update, onError, { enableHighAccuracy: true });
```

Après

```typescript
const watch: number = navigator.geolocation.watchPosition(update, onError, {
  enableHighAccuracy: false, maximumAge: 30_000
});
return () => navigator.geolocation.clearWatch(watch);
```

## GS705

**Attente GPU synchrone dans le rendu répété**

idle · major · heuristic · Attente globale ou immédiate à chaque tour → attente ciblée lors de la réutilisation

**Pourquoi** - Attendre que le GPU termine tout son travail, ou attendre immédiatement une fence fraîchement soumise, peut empêcher le chevauchement entre préparation CPU et exécution GPU.

**Correction** - Conserver plusieurs jeux de ressources en vol et attendre seulement la fence du jeu à réutiliser. Garder les dépendances, la synchronisation de présentation et la gestion des erreurs.

**Quand conserver le code** - Une attente globale peut être nécessaire au démontage ou à la recréation de ressources hors du chemin normal. Vérifier les contraintes de latence et de mémoire et mesurer les chronologies CPU et GPU à cadence comparable.

**Références** - Autres <https://docs.vulkan.org/samples/latest/samples/performance/wait_idle/README.html>

**Cas de référence**

- [cpp/GS705-frame-queue](../../../../../dataset/cases/cpp/GS705-frame-queue)

**c · Vulkan, slots de ressources et fences déjà initialisés**

Avant

```c
while (keep_running()) {
    record_frame(slot);
    submit_frame(slot);
    vkQueueWaitIdle(queue);
}
```

Après

```c
while (keep_running()) {
    wait_and_reset_slot(slot);
    record_frame(slot);
    submit_frame(slot);
    slot = (slot + 1) % frame_slots;
}
```

**cpp · Vulkan, slots de ressources et fences déjà initialisés**

Avant

```cpp
void drawFrame() {
    record_frame(slot);
    submit_frame(slot);
    vkDeviceWaitIdle(device);
}
```

Après

```cpp
void drawFrame() {
    wait_and_reset_slot(slot);
    record_frame(slot);
    submit_frame(slot);
    slot = (slot + 1) % frame_slots;
}
```
