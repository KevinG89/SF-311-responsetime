<style>
body {
  padding: 0 5%;
  font-family: Arial, sans-serif;
  font-size: 17px;
  line-height: 1.75;
}

.wrapper {
  width: 100%;
  max-width: 1100px;
  margin: auto;
}

.wrapper > header,
.wrapper > footer {
  display: none;
}

.wrapper > section {
  width: 100%;
  float: none;
  border: none;
  padding: 40px 0;
}

iframe {
  width: 100%;
  border: none;
  border-radius: 8px;
}

img {
  width: 100%;
}

.chart-scroll {
  width: 100%;
  overflow-x: auto;
}

h1, h2, h3 {
  color: #17365d;
}

h2 {
  margin-top: 40px;
}
</style>

# Do 311 requests take longer to close in San Francisco’s lower-income tracts?

*UC Berkeley CP101, Fall 2026 · Shangrui Guo, Junhao Luo, Ryan Su*

## 1. Introduction

San Francisco's 311 service system allows residents to report non-emergency problems, including street and sidewalk cleaning, graffiti, damaged public property, and parking violations. These services affect the cleanliness, accessibility, and overall quality of the urban environment.

We want to check whether the city (government departments and government contractors) treats lower and higher income census tracts equally when it handles these requests.

Different service requests require different amounts of time and resources. Removing litter from a sidewalk may take several hours, while tree maintenance may require an inspection and scheduling. Differences in the composition of service requests could therefore influence overall closure times across neighborhoods.


### Research Question

> **From 2022 to 2025, does the time to close 311 requests handled by San Francisco City departments and contractors differ by census tract income, even when we compare requests of the same type and the same kind of closure?**

- **Area and unit:** City and County of San Francisco, census tracts.
- **Time frame:** January 2022 to December 2025.
- **Our hypothesis:** Lower-income tracts wait longer than higher-income tracts.---
title: SF 311 response times by census tract
---


## 2. Data

### 2.1 Data Sources

We obtained data from three primary sources.

| Dataset | Source | Purpose |
|---|---|---|
| 311 Cases | DataSF | Service type, location, responsible agency, opening and closing dates |
| ACS 2020–2024 5-year estimates | IPUMS NHGIS | Median household income (B19013) and total population (B01003) |
| 2024 Census Tract Boundaries | IPUMS NHGIS | Assigning requests to census tracts |

The 311 dataset was downloaded month by month through the DataSF API. We verified that the number of downloaded records matched the API total for each month.

The original dataset contained 4,374,680 requests opened between 2020 and 2025. We selected those from 2022 to 2025, so a total of 3,113,792 requests.

### 2.2 Cleaning 311 Dataset

The following cleaning rules were applied sequentially. Each removed observation was counted under the first rule it violated to avoid double-counting.

| Cleaning Rule | Records Removed | Justification |
|---|---:|---|
| Test records | 546 | Artificial records used for testing |
| Request types outside scope | 300,264 | Permit applications, general inquiries, payment status requests, and internal records do not represent comparable location-based services|
| Request subtypes outside scope | 32,354 | Non-repair litter receptacle requests and sewer cases assigned to Water or Hydrant queues involve different service procedures|
| Non-City handlers | 87,805 | External providers such as AT&T, PG&E, and USPS operate outside the City's direct responsibility|
| Duplicate or routing queues | 87,487 | Cases held or redirected |
| Closed as duplicate | 212,826 | Another request covers the same issue |
| Transferred | 25,723 | Responsibility transferred elsewhere |
| Administrative closure | 74,975 | Closed through administrative procedures |
| Not actionable | 45,879 | Invalid, cancelled or incomplete requests |
| Impossible dates | 5,008 | Invalid opening or closing timestamps |
| Missing coordinates | 130,697 | Cannot be mapped to a tract |
| Outside San Francisco | 22 | Outside the geographic study area |

After cleaning, **2,110,206 service requests remained in our dataset.**


### 2.3 Service Request Types

After applying the cleaning and exclusion criteria described in Section 2.2, we retained 16 service request types. These categories involve identifiable geographic locations, services handled by City departments or City contractors, and identifiable service-related actions such as cleaning, repairs, inspections, or enforcement visits.

![16 Service Request Categories](charts/service_categories.png)

### 2.4 Cleaning Census Data

The ACS 2020–2024 5-year estimates contained 244 San Francisco census tracts. We applied the following cleaning criteria to ensure the reliability of our income classification.

- **Missing income estimates:** 10 tracts were excluded because their median household income was unavailable.
- **Unreliable income estimates:** 29 tracts with a coefficient of variation (CV) above 0.30 were excluded to reduce the risk of incorrectly classifying census tracts into income groups.
- **Minimum population:** 2 additional tracts with fewer than 500 residents were excluded to reduce the influence of sparsely populated areas.

The coefficient of variation measures the uncertainty of an estimate relative to its value. We excluded unreliable income estimates because they could result in incorrectly classifying census tracts into income groups.

We also required a minimum population of 500 residents to reduce the influence of sparsely populated tracts.

After matching eligible tracts to the geographic boundary dataset, **203** census tracts were included in our income classification.
<br>

---

## Code and Data Pipeline
Data: SF 311 Cases (DataSF) and ACS 2020–2024 5-year estimates (IPUMS NHGIS).
Code and data pipeline: [GitHub repository]({{ site.github.repository_url }}).
