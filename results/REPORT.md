# Zestawienie wyników – wydajność modułów przestrzennych

## 1. Protokół i dane

* Dane: OpenStreetMap, Warszawa; skale 10/25/50/100 % (deterministyczne podzbiory), układ EPSG:2180, tylko poprawne geometrie.
* Testy trzech silników wykonano na tym samym komputerze, na wspólnych danych i parametrach. MySQL działał na SSD. W PostgreSQL mierzone tabele i indeksy były na SSD, nieaktywne skale i katalog roboczy na tmpfs.
* Każde zapytanie: 20 zestawów parametrów × 3 powtórzenia × N niezależnych przebiegów całości (po 1 przebiegu rozgrzewającym); wariant bez indeksów: 10 zestawów.
* Podawana średnia = średnia z jednostek (przebieg, zestaw parametrów), „±” = przedział ufności 95 % średniej (1,96·sd/√n). Duże sd wynika z różnej wielkości wyników dla różnych parametrów, nie z niestabilności pomiaru; powtarzalność mierzy kolumna „rozrzut przebiegów” w sekcji 6.
* Próbki na zapytanie (skala 100 %): PostgreSQL n=60 jednostek (180 próbek), MySQL n=60 jednostek (180 próbek), MongoDB n=60 jednostek (180 próbek).

**PostgreSQL:** `PostgreSQL 17.5 (Debian 17.5-1.pgdg110+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 10.2.1-6) 10.2.1 202`  

**MySQL:** `MySQL 8.4.13`  

**MongoDB:** `MongoDB 9.0.8`  

MongoDB używa GeoJSON w WGS84. Q5 agreguje pola obliczone przy imporcie w EPSG:2180. Q7 obejmuje wywołania z klienta. Czasy pochodzą z maszyny opisanej w `mongodb/env.txt`.

* liczności s10 (POI / drogi / obszary) = 6819 / 37158 / 53413
* liczności s25 (POI / drogi / obszary) = 17145 / 92152 / 134356
* liczności s50 (POI / drogi / obszary) = 34493 / 184799 / 268714
* liczności s100 (POI / drogi / obszary) = 69008 / 369615 / 536093
* liczności s10_noidx (POI / drogi / obszary) = 6819 / 37158 / 53413

## 2. Średni czas zapytania [ms] (indeksy podstawowe)

| Zapytanie | PostgreSQL 10% | PostgreSQL 25% | PostgreSQL 50% | PostgreSQL 100% | MySQL 10% | MySQL 25% | MySQL 50% | MySQL 100% | MongoDB 10% | MongoDB 25% | MongoDB 50% | MongoDB 100% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Q1a** punkt w obszarze | 0.24 ±0.03 | 0.21 ±0.02 | 0.23 ±0.02 | 0.20 ±0.02 | 0.28 ±0.05 | 0.31 ±0.05 | 0.34 ±0.05 | 0.52 ±0.08 | 1.24 ±0.04 | 1.52 ±0.08 | 1.81 ±0.12 | 2.44 ±0.18 |
| **Q1b** drogi ≤5 m od punktu | 0.10 ±0.01 | 0.12 ±0.02 | 0.17 ±0.01 | 0.11 ±0.01 | 0.31 ±0.05 | 0.31 ±0.04 | 0.39 ±0.06 | 0.44 ±0.06 | 1.49 ±0.10 | 1.50 ±0.04 | 1.62 ±0.05 | 1.87 ±0.07 |
| **Q2a** drogi × odcinek | 0.19 ±0.02 | 0.27 ±0.03 | 0.40 ±0.04 | 0.57 ±0.07 | 0.43 ±0.08 | 0.56 ±0.07 | 0.93 ±0.14 | 1.37 ±0.17 | 1.61 ±0.06 | 2.04 ±0.09 | 2.34 ±0.15 | 3.29 ±0.25 |
| **Q2b** obszary × kwadrat 1 km | 0.53 ±0.03 | 1.13 ±0.08 | 2.27 ±0.18 | 4.19 ±0.49 | 1.81 ±0.20 | 3.88 ±0.31 | 6.98 ±0.49 | 11.18 ±0.64 | 8.12 ±0.54 | 16.83 ±1.31 | 26.86 ±1.91 | 48.04 ±3.40 |
| **Q3a** POI w kwadracie 4 km | 1.70 ±0.26 | 4.23 ±0.68 | 8.93 ±1.43 | 16.35 ±2.64 | 6.06 ±0.82 | 11.62 ±1.44 | 19.21 ±2.45 | 33.02 ±4.39 | 9.61 ±1.04 | 18.80 ±2.21 | 33.88 ±4.27 | 60.68 ±8.14 |
| **Q3b** budynki w dużym obszarze | 5.03 ±0.97 | 11.97 ±2.46 | 22.60 ±4.61 | 47.09 ±9.62 | 2.19 ±0.29 | 4.18 ±0.65 | 7.47 ±1.15 | 13.26 ±2.11 | 13.50 ±0.91 | 23.84 ±1.68 | 40.24 ±3.50 | 68.36 ±5.09 |
| **Q4a** 10 najbliższych (kNN) | 0.66 ±0.07 | 0.65 ±0.07 | 0.62 ±0.08 | 0.68 ±0.08 | 1.81 ±0.11 | 3.57 ±0.10 | 6.53 ±0.20 | 11.54 ±0.22 | 18.75 ±1.35 | 20.53 ±1.18 | 21.02 ±1.34 | 22.06 ±1.88 |
| **Q4b** POI w promieniu 500 m | 0.12 ±0.02 | 0.14 ±0.02 | 0.14 ±0.01 | 0.23 ±0.03 | 0.46 ±0.08 | 0.66 ±0.10 | 1.02 ±0.14 | 1.94 ±0.54 | 1.62 ±0.08 | 2.17 ±0.16 | 2.93 ±0.27 | 4.41 ±0.56 |
| **Q5a** suma pól budynków | 2.67 ±0.17 | 7.94 ±1.12 | 13.19 ±0.94 | 23.30 ±1.29 | 7.06 ±0.43 | 17.66 ±1.11 | 34.32 ±2.18 | 64.62 ±3.84 | 114 ±9.29 | 284 ±23.03 | 539 ±44.51 | 1 044 ±85.85 |
| **Q5b** 10 największych budynków | 19.69 ±1.36 | 27.13 ±1.34 | 38.63 ±1.50 | 57.48 ±1.32 | 107 ±2.12 | 279 ±5.11 | 560 ±12.02 | 1 082 ±18.48 | 86.75 ±0.91 | 219 ±2.64 | 424 ±7.56 | 856 ±8.31 |
| **Q6** drogi ≤1 km wg odległości | 0.95 ±0.08 | 2.92 ±1.02 | 5.59 ±1.30 | 9.41 ±1.43 | 11.01 ±0.95 | 24.00 ±2.04 | 46.86 ±4.13 | 88.42 ±7.80 | 12.51 ±0.86 | 23.95 ±1.82 | 43.08 ±3.62 | 86.96 ±6.72 |
| **Q7a** korel.: szkoły → restauracje 300 m | 0.36 ±0.04 | 0.53 ±0.05 | 1.38 ±0.16 | 3.33 ±0.46 | 4.63 ±0.68 | 26.55 ±3.47 | 128 ±17.96 | 462 ±57.19 | 5.31 ±0.69 | 13.81 ±1.72 | 38.33 ±5.44 | 85.12 ±11.75 |
| **Q7b** korel.: apteki → najbliższa droga | 0.52 ±0.05 | 0.92 ±0.09 | 1.71 ±0.13 | 4.51 ±0.47 | 9.42 ±1.17 | 57.34 ±7.99 | 205 ±27.92 | 932 ±142 | 15.46 ±1.75 | 63.32 ±8.04 | 192 ±23.75 | 753 ±106 |
| **Q7c** korel.: join budynki × POI | 0.95 ±0.10 | 2.10 ±0.23 | 3.92 ±0.32 | 7.14 ±0.62 | 153 ±13.22 | 449 ±10.11 | 879 ±17.05 | 1 859 ±23.70 | 97.56 ±9.66 | 239 ±21.54 | 473 ±42.45 | 988 ±87.07 |

### 2b. Estymata odporna: mediana ze średnich poszczególnych przebiegów [ms]

Używana w sekcjach 3–5. Odporna na pojedynczy przebieg zakłócony przez inne obciążenie maszyny (np. inne procesy).

| Zapytanie | PostgreSQL 10% | PostgreSQL 25% | PostgreSQL 50% | PostgreSQL 100% | MySQL 10% | MySQL 25% | MySQL 50% | MySQL 100% | MongoDB 10% | MongoDB 25% | MongoDB 50% | MongoDB 100% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Q1a** punkt w obszarze | 0.25 | 0.21 | 0.23 | 0.20 | 0.28 | 0.33 | 0.34 | 0.53 | 1.24 | 1.51 | 1.82 | 2.52 |
| **Q1b** drogi ≤5 m od punktu | 0.10 | 0.12 | 0.17 | 0.11 | 0.31 | 0.30 | 0.38 | 0.40 | 1.41 | 1.52 | 1.63 | 1.89 |
| **Q2a** drogi × odcinek | 0.19 | 0.29 | 0.40 | 0.59 | 0.42 | 0.57 | 0.90 | 1.35 | 1.66 | 1.98 | 2.34 | 3.41 |
| **Q2b** obszary × kwadrat 1 km | 0.54 | 1.20 | 2.32 | 4.04 | 1.83 | 3.94 | 7.03 | 11.55 | 8.11 | 16.71 | 28.08 | 49.35 |
| **Q3a** POI w kwadracie 4 km | 1.66 | 4.45 | 8.92 | 15.63 | 6.03 | 12.25 | 20.02 | 34.15 | 9.54 | 18.82 | 35.05 | 62.91 |
| **Q3b** budynki w dużym obszarze | 4.97 | 11.61 | 22.07 | 46.97 | 2.24 | 4.25 | 7.28 | 13.17 | 13.24 | 23.68 | 42.00 | 71.23 |
| **Q4a** 10 najbliższych (kNN) | 0.67 | 0.66 | 0.55 | 0.66 | 1.84 | 3.50 | 6.50 | 11.69 | 18.78 | 20.29 | 22.22 | 23.25 |
| **Q4b** POI w promieniu 500 m | 0.12 | 0.14 | 0.13 | 0.23 | 0.43 | 0.62 | 0.98 | 1.91 | 1.64 | 2.19 | 2.95 | 4.61 |
| **Q5a** suma pól budynków | 2.71 | 8.15 | 12.58 | 23.59 | 7.41 | 18.89 | 35.34 | 64.64 | 114 | 284 | 565 | 1 057 |
| **Q5b** 10 największych budynków | 22.93 | 29.20 | 36.43 | 58.26 | 111 | 292 | 586 | 1 081 | 87.36 | 218 | 443 | 864 |
| **Q6** drogi ≤1 km wg odległości | 0.89 | 3.08 | 5.32 | 9.63 | 11.59 | 25.07 | 49.29 | 90.41 | 11.93 | 24.53 | 45.85 | 86.33 |
| **Q7a** korel.: szkoły → restauracje 300 m | 0.37 | 0.53 | 1.28 | 3.24 | 4.69 | 27.48 | 133 | 462 | 5.24 | 14.04 | 38.59 | 87.87 |
| **Q7b** korel.: apteki → najbliższa droga | 0.55 | 0.88 | 1.67 | 4.39 | 9.72 | 60.31 | 217 | 915 | 15.28 | 64.54 | 190 | 752 |
| **Q7c** korel.: join budynki × POI | 0.98 | 2.15 | 4.04 | 7.20 | 160 | 472 | 895 | 1 905 | 97.31 | 245 | 492 | 1 008 |

## 3. Porównanie systemów (stosunek czasów – mediany ze średnich przebiegów; >1 = pierwszy wolniejszy)

| Zapytanie | MySQL/PostgreSQL 10% | MySQL/PostgreSQL 25% | MySQL/PostgreSQL 50% | MySQL/PostgreSQL 100% | MongoDB/PostgreSQL 10% | MongoDB/PostgreSQL 25% | MongoDB/PostgreSQL 50% | MongoDB/PostgreSQL 100% | szybszy @100 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Q1a** punkt w obszarze | 1.15× | 1.57× | 1.49× | 2.68× | 5.02× | 7.25× | 7.88× | 12.7× | PostgreSQL |
| **Q1b** drogi ≤5 m od punktu | 3.16× | 2.60× | 2.28× | 3.71× | 14.4× | 13.0× | 9.87× | 17.3× | PostgreSQL |
| **Q2a** drogi × odcinek | 2.24× | 1.95× | 2.25× | 2.29× | 8.87× | 6.81× | 5.85× | 5.77× | PostgreSQL |
| **Q2b** obszary × kwadrat 1 km | 3.38× | 3.29× | 3.03× | 2.86× | 15.0× | 13.9× | 12.1× | 12.2× | PostgreSQL |
| **Q3a** POI w kwadracie 4 km | 3.62× | 2.75× | 2.24× | 2.18× | 5.73× | 4.23× | 3.93× | 4.02× | PostgreSQL |
| **Q3b** budynki w dużym obszarze | 0.45× | 0.37× | 0.33× | 0.28× | 2.66× | 2.04× | 1.90× | 1.52× | MySQL |
| **Q4a** 10 najbliższych (kNN) | 2.75× | 5.33× | 11.8× | 17.8× | 28.1× | 30.9× | 40.3× | 35.4× | PostgreSQL |
| **Q4b** POI w promieniu 500 m | 3.53× | 4.59× | 7.43× | 8.28× | 13.4× | 16.2× | 22.3× | 20.0× | PostgreSQL |
| **Q5a** suma pól budynków | 2.74× | 2.32× | 2.81× | 2.74× | 42.0× | 34.9× | 44.9× | 44.8× | PostgreSQL |
| **Q5b** 10 największych budynków | 4.83× | 9.99× | 16.1× | 18.6× | 3.81× | 7.48× | 12.2× | 14.8× | PostgreSQL |
| **Q6** drogi ≤1 km wg odległości | 13.0× | 8.13× | 9.27× | 9.38× | 13.4× | 7.95× | 8.62× | 8.96× | PostgreSQL |
| **Q7a** korel.: szkoły → restauracje 300 m | 12.7× | 52.2× | 103.6× | 142.7× | 14.2× | 26.6× | 30.1× | 27.1× | PostgreSQL |
| **Q7b** korel.: apteki → najbliższa droga | 17.8× | 68.6× | 129.3× | 208.4× | 28.0× | 73.4× | 113.6× | 171.1× | PostgreSQL |
| **Q7c** korel.: join budynki × POI | 163.8× | 218.9× | 221.9× | 264.6× | 99.5× | 113.7× | 121.8× | 140.0× | PostgreSQL |

## 4. Skalowalność: czas @100 % / czas @10 % (dane rosną 10×)

Wartość ≈1 → czas praktycznie niezależny od ilości danych (indeks), ≈10 → liniowo, >10 → szybciej niż liniowo.

| Zapytanie | PostgreSQL | MySQL | MongoDB |
|---|---:|---:|---:|
| **Q1a** punkt w obszarze | 0.81× | 1.89× | 2.03× |
| **Q1b** drogi ≤5 m od punktu | 1.11× | 1.30× | 1.34× |
| **Q2a** drogi × odcinek | 3.16× | 3.23× | 2.06× |
| **Q2b** obszary × kwadrat 1 km | 7.49× | 6.32× | 6.09× |
| **Q3a** POI w kwadracie 4 km | 9.39× | 5.67× | 6.59× |
| **Q3b** budynki w dużym obszarze | 9.45× | 5.88× | 5.38× |
| **Q4a** 10 najbliższych (kNN) | 0.98× | 6.34× | 1.24× |
| **Q4b** POI w promieniu 500 m | 1.89× | 4.44× | 2.81× |
| **Q5a** suma pól budynków | 8.71× | 8.72× | 9.30× |
| **Q5b** 10 największych budynków | 2.54× | 9.77× | 9.89× |
| **Q6** drogi ≤1 km wg odległości | 10.8× | 7.80× | 7.23× |
| **Q7a** korel.: szkoły → restauracje 300 m | 8.78× | 98.5× | 16.8× |
| **Q7b** korel.: apteki → najbliższa droga | 8.04× | 94.2× | 49.2× |
| **Q7c** korel.: join budynki × POI | 7.36× | 11.9× | 10.4× |

## 5. Wpływ indeksów i indeksu kompozytowego

### 5a. Bez indeksów vs z indeksami (skala 10 %, mediana ze średnich przebiegów)

| Zapytanie | PostgreSQL bez idx [ms] | PostgreSQL z idx [ms] | PostgreSQL przyspieszenie | MySQL bez idx [ms] | MySQL z idx [ms] | MySQL przyspieszenie | MongoDB bez idx [ms] | MongoDB z idx [ms] | MongoDB przyspieszenie |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Q1a** punkt w obszarze | 22.48 | 0.25 | 91.0× | 165 | 0.28 | 583.7× | 1 619 | 1.24 | 1304.4× |
| **Q1b** drogi ≤5 m od punktu | 9.88 | 0.10 | 100.8× | 118 | 0.31 | 380.1× | 225 | 1.41 | 159.4× |
| **Q2a** drogi × odcinek | 7.78 | 0.19 | 41.6× | 115 | 0.42 | 275.0× | 175 | 1.66 | 105.6× |
| **Q2b** obszary × kwadrat 1 km | 23.04 | 0.54 | 42.7× | 219 | 1.83 | 120.1× | 1 398 | 8.11 | 172.5× |
| **Q3a** POI w kwadracie 4 km | 1.45 | 1.66 | 0.87× | 24.75 | 6.03 | 4.11× | 20.53 | 9.54 | 2.15× |
| **Q3b** budynki w dużym obszarze | 24.07 | 4.97 | 4.84× | 358 | 2.24 | 159.9× | 704 | 13.24 | 53.2× |
| **Q4a** 10 najbliższych (kNN) | 0.66 | 0.67 | 0.99× | 3.93 | 1.84 | 2.13× | 6.40 | 18.78 | 0.34× |
| **Q4b** POI w promieniu 500 m | 0.48 | 0.12 | 3.93× | 3.33 | 0.43 | 7.74× | 5.09 | 1.64 | 3.11× |
| **Q5a** suma pól budynków | 28.32 | 2.71 | 10.5× | 140 | 7.41 | 18.9× | 703 | 114 | 6.19× |
| **Q5b** 10 największych budynków | 19.73 | 22.93 | 0.86× | 95.79 | 111 | 0.87× | 62.33 | 87.36 | 0.71× |
| **Q6** drogi ≤1 km wg odległości | 10.52 | 0.89 | 11.8× | 127 | 11.59 | 11.0× | 196 | 11.93 | 16.4× |
| **Q7a** korel.: szkoły → restauracje 300 m | 5.69 | 0.37 | 15.4× | 8.84 | 4.69 | 1.88× | 16.21 | 5.24 | 3.10× |
| **Q7b** korel.: apteki → najbliższa droga | 62.83 | 0.55 | 115.1× | 1 083 | 9.72 | 111.4× | 258 | 15.28 | 16.9× |
| **Q7c** korel.: join budynki × POI | 209 | 0.98 | 213.4× | 820 | 160 | 5.12× | 748 | 97.31 | 7.68× |

### 5b. PostgreSQL: dodatkowy indeks kompozytowy GiST `(category, geom)` / `(kind, geom)` vs indeksy podstawowe

Wariant `comp` = indeksy podstawowe + indeksy kompozytowe (planer wybiera najlepszy). Przyspieszenie = czas(idx) / czas(comp); >1 → kompozytowy pomaga, <1 → szkodzi.

| Zapytanie | idx 10% [ms] | idx 25% [ms] | idx 50% [ms] | idx 100% [ms] | comp 10% [ms] | comp 25% [ms] | comp 50% [ms] | comp 100% [ms] | przyspieszenie 10% | przyspieszenie 25% | przyspieszenie 50% | przyspieszenie 100% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Q1a** punkt w obszarze | 0.25 | 0.21 | 0.23 | 0.20 | 0.26 | 0.26 | 0.40 | 0.51 | 0.94× | 0.80× | 0.57× | 0.39× |
| **Q1b** drogi ≤5 m od punktu | 0.10 | 0.12 | 0.17 | 0.11 | 0.10 | 0.14 | 0.13 | 0.12 | 0.93× | 0.81× | 1.27× | 0.87× |
| **Q2a** drogi × odcinek | 0.19 | 0.29 | 0.40 | 0.59 | 0.17 | 0.23 | 0.38 | 0.54 | 1.11× | 1.25× | 1.05× | 1.10× |
| **Q2b** obszary × kwadrat 1 km | 0.54 | 1.20 | 2.32 | 4.04 | 0.60 | 1.16 | 2.36 | 4.19 | 0.90× | 1.04× | 0.98× | 0.97× |
| **Q3a** POI w kwadracie 4 km | 1.66 | 4.45 | 8.92 | 15.63 | 1.96 | 4.22 | 9.09 | 15.86 | 0.85× | 1.05× | 0.98× | 0.99× |
| **Q3b** budynki w dużym obszarze | 4.97 | 11.61 | 22.07 | 46.97 | 5.14 | 11.16 | 23.73 | 48.44 | 0.97× | 1.04× | 0.93× | 0.97× |
| **Q4a** 10 najbliższych (kNN) | 0.67 | 0.66 | 0.55 | 0.66 | 0.18 | 0.20 | 0.29 | 0.30 | 3.80× | 3.25× | 1.89× | 2.18× |
| **Q4b** POI w promieniu 500 m | 0.12 | 0.14 | 0.13 | 0.23 | 0.10 | 0.13 | 0.16 | 0.17 | 1.22× | 1.07× | 0.83× | 1.37× |
| **Q5a** suma pól budynków | 2.71 | 8.15 | 12.58 | 23.59 | 2.74 | 8.25 | 13.28 | 23.06 | 0.99× | 0.99× | 0.95× | 1.02× |
| **Q5b** 10 największych budynków | 22.93 | 29.20 | 36.43 | 58.26 | 23.42 | 31.00 | 39.09 | 60.59 | 0.98× | 0.94× | 0.93× | 0.96× |
| **Q6** drogi ≤1 km wg odległości | 0.89 | 3.08 | 5.32 | 9.63 | 0.97 | 3.13 | 5.74 | 9.48 | 0.92× | 0.98× | 0.93× | 1.02× |
| **Q7a** korel.: szkoły → restauracje 300 m | 0.37 | 0.53 | 1.28 | 3.24 | 0.24 | 0.54 | 1.52 | 2.58 | 1.52× | 0.98× | 0.84× | 1.26× |
| **Q7b** korel.: apteki → najbliższa droga | 0.55 | 0.88 | 1.67 | 4.39 | 0.37 | 0.79 | 1.42 | 4.26 | 1.46× | 1.12× | 1.18× | 1.03× |
| **Q7c** korel.: join budynki × POI | 0.98 | 2.15 | 4.04 | 7.20 | 2.90 | 2.05 | 27.18 | 7.66 | 0.34× | 1.05× | 0.15× | 0.94× |

### 5c. Rozmiary tabel i indeksów (skala 100 %, MB)

| SZBD | wariant | dane [MB] | indeksy [MB] |
|---|---:|---:|---:|
| PostgreSQL | idx | 227.3 | 65.1 |
| PostgreSQL | comp | 227.3 | 109.9 |
| MySQL | idx | 211.8 | 14.0 |
| MongoDB | idx | 208.5 | 34.4 |

Uwaga: `information_schema` MySQL najpewniej nie wlicza indeksów SPATIAL do `index_length` (14 MB to praktycznie tylko B-tree) – rozmiaru indeksów przestrzennych MySQL nie należy porównywać z PostgreSQL bez weryfikacji (`mysql.innodb_index_stats`).

## 6. Powtarzalność: rozrzut średnich między niezależnymi przebiegami (max−min)/średnia [%]

| Zapytanie | PostgreSQL 10% | PostgreSQL 100% | MySQL 10% | MySQL 100% | MongoDB 10% | MongoDB 100% |
|---|---:|---:|---:|---:|---:|---:|
| **Q1a** punkt w obszarze | 14.2 | 51.1 | 11.4 | 15.2 | 1.4 | 15.8 |
| **Q1b** drogi ≤5 m od punktu | 26.3 | 27.0 | 12.3 | 30.8 | 20.1 | 11.4 |
| **Q2a** drogi × odcinek | 15.0 | 20.0 | 26.0 | 13.9 | 12.2 | 22.2 |
| **Q2b** obszary × kwadrat 1 km | 13.1 | 26.4 | 18.5 | 20.2 | 1.8 | 19.8 |
| **Q3a** POI w kwadracie 4 km | 10.1 | 23.7 | 11.3 | 24.1 | 5.3 | 16.2 |
| **Q3b** budynki w dużym obszarze | 12.2 | 14.9 | 12.7 | 18.3 | 6.2 | 19.3 |
| **Q4a** 10 najbliższych (kNN) | 19.6 | 17.8 | 18.6 | 16.6 | 10.4 | 25.1 |
| **Q4b** POI w promieniu 500 m | 51.3 | 27.5 | 34.0 | 15.2 | 7.9 | 33.5 |
| **Q5a** suma pól budynków | 5.1 | 4.3 | 20.2 | 18.6 | 2.0 | 15.6 |
| **Q5b** 10 największych budynków | 57.7 | 12.1 | 17.2 | 16.0 | 3.0 | 2.8 |
| **Q6** drogi ≤1 km wg odległości | 27.0 | 14.6 | 21.2 | 16.6 | 15.1 | 2.6 |
| **Q7a** korel.: szkoły → restauracje 300 m | 31.9 | 15.2 | 16.7 | 18.6 | 5.5 | 10.6 |
| **Q7b** korel.: apteki → najbliższa droga | 30.3 | 16.7 | 18.4 | 9.0 | 3.9 | 1.2 |
| **Q7c** korel.: join budynki × POI | 30.1 | 3.5 | 15.5 | 9.0 | 4.0 | 6.1 |

## 7. Uwagi interpretacyjne

* Rozrzut średnich z trzech przebiegów podano w sekcji 6. W Q5 MongoDB agreguje pola zapisane przy imporcie, a silniki SQL liczą pola podczas zapytania.
* MySQL: brak ST_DWithin i kNN z indeksem oraz korelowanego LATERAL z indeksem – zapytania Q4a, Q7a–c zapisane alternatywnie (patrz `mysql/queries.sql`).

### MongoDB

W Q6 przy skali 10% liczności różnią się w 3 z 10 wspólnych zestawów parametrów (maksymalna różnica 1). Wariant z indeksem stosuje odległość sferyczną, a skan bez indeksu odległość w EPSG:2180. Próg wyboru dróg wynosi 1 km.

* **Q4a** 10 najbliższych (kNN) przy wzroście skali z 10% do 100%: 18.78 ms → 23.25 ms (1.24×).
* **Q5a** suma pól budynków przy wzroście skali z 10% do 100%: 114 ms → 1 057 ms (9.30×).
* **Q7c** korel.: join budynki × POI przy wzroście skali z 10% do 100%: 97.31 ms → 1 008 ms (10.4×).

Q4a pobiera sąsiadów przez indeks 2dsphere. W Q5a silnik sumuje zapisany atrybut area_m2. W Q7c z indeksem klient wysyła jedno dodatkowe zapytanie na budynek, więc liczba budynków w oknie wpływa również na liczbę przejść między klientem a serwerem.

Liczba przekroczeń limitu czasu: PostgreSQL: 0, MySQL: 0, MongoDB: 0
