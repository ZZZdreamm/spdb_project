# MongoDB

Benchmark korzysta z tych samych CSV, kolumny `bucket` i 20 zestawów z `params/params.json` co benchmarki SQL. Poniższe polecenia wykonuje się z głównego katalogu repozytorium (Python 3.11+).

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r mongodb/requirements.txt
docker compose -f mongodb/docker-compose.yml up -d
python mongodb/01_load.py
python mongodb/benchmark.py --scales s10 --nparams 3 --reps 1 --runs 1 --out /tmp/spdb-mongo-test --fresh
python mongodb/benchmark.py --runs 3 --fresh
python mongodb/benchmark.py --explain
python common/summarize.py mongodb
python common/report.py
python common/compare_rowcounts.py postgres mongodb
```

Importer oczekuje plików `data/processed/{pois,roads,areas}.csv` i kontroluje ich sumy z manifestem. Dane można przygotować przez `bash common/prepare_data.sh`. Ta operacja pobiera aktualny eksport, jeśli brakuje lokalnego PBF, i ponownie zapisuje manifest i parametry. Porównanie silników wymaga tej samej migawki oraz tych samych parametrów.

## Schemat i indeksy

W dedykowanych bazach `s10`, `s25`, `s50`, `s100`, `s10_noidx` importer zastępuje kolekcje `pois`, `roads` i `areas`. Kolekcja `benchmark_meta` przechowuje manifest kompletnego importu. Dokument zawiera liczbowe `_id` z kolumny `id`, źródłowe `osm_id`, nazwę i geometrię GeoJSON w kolejności długość, szerokość geograficzna. Importer sprawdza poprawność geometrii w źródłowym EPSG:2180 przed transformacją.

| Kolekcja | Geometria | Dodatkowe pola |
|---|---|---|
| pois | Point | category, wkb2180 |
| roads | LineString | highway, wkb2180 |
| areas | Polygon lub MultiPolygon | kind, subtype, area_m2 |

Każda kolekcja ma indeks na `_id`. Wariant `idx` dodaje `2dsphere` na `geom` i zwykłe indeksy na `pois.category` i `areas.kind`. Rozmiary w `sizes.csv` sumują przydzielone miejsce na dane WiredTiger i wszystkie indeksy kolekcji w MiB.

## Zapytania i interpretacja

`queries.py` zawiera definicje wszystkich zapytań. Polecenie `python mongodb/queries.py Q4a --scale s100 --param-idx 0` wykonuje zapytanie i wypisuje pełny wynik w JSON.

| Zapytania | Realizacja |
|---|---|
| Q1a, Q2a, Q2b | Przecięcie z punktem, odcinkiem lub kwadratem przez `$geoIntersects`. |
| Q3a, Q3b | Zawieranie POI w kwadracie lub budynku w zadanym obszarze przez `$geoWithin`. |
| Q1b, Q4a, Q6 | `$geoNear` zwraca drogi do 5 m, k najbliższych POI kategorii albo drogi do 1 km z odległością. |
| Q4b | Punkty wskazanej kategorii wewnątrz koła przez `$centerSphere`. |
| Q5a, Q5b | Agregacja lub sortowanie po `area_m2`. Pole liczy Shapely przy imporcie. Czasy SQL obejmują również obliczenie pola. |
| Q7a, Q7b, Q7c | Klient wybiera szkoły, apteki lub budynki w oknie i dla każdego obiektu wykonuje zapytanie o liczbę restauracji, najbliższą drogę lub liczbę POI. Czas obejmuje wszystkie wywołania i transfer. |

Wariant `noidx` wykonuje predykaty zawierania i przecięcia przez skan. Operacje wymagające `$geoNear` korzystają w tym wariancie ze skanu kandydatów i odległości liczonych przez klienta z geometrii WKB w EPSG:2180. W Q7b bez indeksu klient wczytuje drogi raz na zapytanie i oblicza odległości dla kolejnych aptek. W Q7c bez indeksu pobiera punkty z okna i sprawdza ich zawieranie w budynkach przez Shapely w lon/lat. Porównanie `idx/noidx` dla tych operacji obejmuje również zmianę algorytmu i transferu. Wyniki odległości sferycznych, klasyfikacja punktów na granicy i liczności w pobliżu progu mogą różnić się od SQL.

## Wyniki

`benchmark.py` zapisuje w `results/mongodb/` pliki `results.csv`, `env.txt`, `sizes.csv` (przy skali 100%) i `plans/Q*_s100.txt` (z opcją `--explain`). Plan zawiera `executionStats` dla pierwszego zestawu parametrów, a w Q7 również plan wewnętrzny dla pierwszego obiektu, jeśli zapytanie zewnętrzne zwróciło dane. Skrypt mierzy pełny wynik po rozgrzewce, domyślnie po trzy powtórzenia w trzech przebiegach, z limitem 120 s. `noidx` używa pierwszych dziesięciu zestawów. `--fresh` nadpisuje surowe pomiary. `--uri` pozwala użyć innej lokalnej instancji. Dokładną wersję serwera i sygnatury danych zapisuje `env.txt`.

Wszystkie trzy silniki przetestowano na tym samym komputerze i wspólnej migawce OSM. Pełny zbiór obejmuje 69 008 POI, 369 615 dróg i 536 093 poprawne obszary. [Wyniki porównania](../results/REPORT.md).
