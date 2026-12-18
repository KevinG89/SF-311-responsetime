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
- **Our hypothesis:** Lower-income tracts wait longer than higher-income tracts.


## 2. Data

### 2.1 Data Sources

We obtained data from three primary sources.

**Table 1. Data Source**

| Dataset | Source | Purpose |
|---|---|---|
| 311 Cases | DataSF | Service type, location, responsible agency, opening and closing dates |
| ACS 2020–2024 5-year estimates | IPUMS NHGIS | Median household income (B19013) and total population (B01003) |
| 2024 Census Tract Boundaries | IPUMS NHGIS | Assigning requests to census tracts |

The original dataset contained 4,374,680 requests opened between 2020 and 2025. We selected those from 2022 to 2025, so a total of 3,113,792 requests.

### 2.2 Cleaning 311 Dataset

The following cleaning rules were applied sequentially. Each removed observation was counted under the first rule it violated to avoid double-counting.

**Table 2. Data Cleaning Rules**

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

After cleaning, **2,110,206 service requests remained in dataset.**


### 2.3 Service Request Types

After applying the cleaning and exclusion criteria described in Section 2.2, we retained 16 service request types. These categories involve identifiable geographic locations, services handled by City departments or City contractors, and identifiable service-related actions such as cleaning, repairs, inspections, or enforcement visits.

![16 Service Request Categories](charts/service_categories.png)

### 2.4 Cleaning Census Data

The ACS 2020–2024 5-year estimates contained 244 San Francisco census tracts. We applied the following cleaning criteria to ensure the reliability of our income classification.

- **Missing income estimates:** 10 tracts were excluded because their median household income was unavailable.
- **Unreliable income estimates:** 29 tracts with a coefficient of variation (CV) above 0.30 were excluded to reduce the risk of incorrectly classifying census tracts into income groups.
- **Minimum population:** 2 additional tracts with fewer than 500 residents were excluded to reduce the influence of sparsely populated areas.

The coefficient of variation measures the uncertainty of an estimate relative to its value. We excluded unreliable income estimates because they could result in incorrectly classifying census tracts into income groups.

After matching eligible tracts to the geographic boundary dataset, **203** census tracts were included in our income classification.

## 3. Methods

### 3.1 Spatial Join

We converted each request's longitude and latitude into a geographic point using Geopandas' `gpd.points_from_xy()` and projected both the request points and census tract boundaries to EPSG:2227 (NAD83 / California zone 3, feet). We use this because it can best reflect the San Francisco Area map.

We used GeoPandas’ spatial join `gpd.sjoin()` with the "within" predicate to identify the census tract containing each request. For unmatched points, an additional intersection check is enforced to identify points located directly on tract boundaries.

**Table 3. Spatial Join Results**

| Spatial Join Result | Requests |
|---|---:|
| Cleaned requests | 2,110,206 |
| Successfully assigned to census tracts | 2,109,643 |
| Unmatched requests | 563 |
| Requests with an eligible income group | 1,754,417 |

We kept unmatched observations in the cleaned dataset and excluded them from tract-level summaries. Unlike the nearest-tract assignment proposed initially, this helps avoid assigning uncertain locations to potentially incorrect tracts.

### 3.2 Income Classification

We used each tract’s median household income from the ACS 2020–2024 5-year estimates.

We ranked the 203 eligible census tracts by income and divided them into four approximately equal groups using quantile classification.

**Table 4. Income Quartile Classification**

| Income Group | Median Household Income | Tracts | Requests |
|---|---:|---:|---:|
| Q1 — Lowest | $18,217–$113,920 | 51 | 430,195 |
| Q2 | $115,125–$156,156 | 51 | 522,978 |
| Q3 | $156,713–$189,875 | 50 | 445,818 |
| Q4 — Highest | $190,625–$250,000+ | 51 | 355,426 |

Quantile classification allows comparisons between groups containing approximately the same number of census tracts despite the uneven distribution of household income across San Francisco.

We gave each request the income group of the tract it falls in, using the census tract ID (GEOID) from the spatial join.

### 3.3 Measuring Closure Time

For each request, we calculated the time between its opening and closing timestamps.

> **Time to Close = Closed Date − Opened Date**

We used the median because a few requests stay open for months and pull the average up.

Requests closed in a later calendar year were assigned to the year in which they were originally opened.

### 3.4 Comparing Similar Service Requests

The meaning of a closed request varies across service categories. We classified requests into four closure kinds.

**Table 5: Closure Kind Clarification**

| Closure Kind | Meaning |
|---|--- |
| Work Done | Cleaning, repair or removal performed | 
| Officer Visit | An officer or outreach team visits the location | 
| Owner Notified | The City inspects or notifies the property owner | 
| Inspected and Scheduled | The issue is scheduled for future work | 

We want to specify this because a service type could fall into multiple clousure kind. For example, graffiti on public property may be removed by a City department (Work Done), while graffiti on private property may result in the property owner receiving a notice (Owner Notified). Combining these cases would compare two different administrative processes.

Separating the 16 request types by closure kind produced 20 distinct comparison groups, so not every service type have multiple closure kinds.

We used the pandas `groupby()` function to aggregate requests by service type, closure kind, and income quartile. For each group, we calculated the median closure time, number of closed requests, and percentage of requests still open.

## 4. Results and Analysis

To keep the visualizations consistent, we assigned color to each income quartiles. Specifically: 
<div style="background:#f7f9fc; border:1px solid #e2e8f0; border-radius:10px; padding:18px 24px; margin:20px 0 30px;">

  <div style="font-size:16px; font-weight:600; color:#19365c; margin-bottom:14px;">
    Tract Median Household Income
  </div>

  <div style="display:flex; flex-wrap:wrap; gap:14px 32px; align-items:center; font-size:15px; color:#444;">

    <span style="display:flex; align-items:center; gap:8px;">
      <span style="background:#e08a3c; width:18px; height:18px; border-radius:4px;"></span>
      Q1 (Lowest)
    </span>

    <span style="display:flex; align-items:center; gap:8px;">
      <span style="background:#d9c3a8; width:18px; height:18px; border-radius:4px;"></span>
      Q2
    </span>

    <span style="display:flex; align-items:center; gap:8px;">
      <span style="background:#91b1d6; width:18px; height:18px; border-radius:4px;"></span>
      Q3
    </span>

    <span style="display:flex; align-items:center; gap:8px;">
      <span style="background:#1f4e79; width:18px; height:18px; border-radius:4px;"></span>
      Q4 (Highest)
    </span>

  </div>
</div>

### 4.1 Geographic Distribution of 311 Service Requests

Figure 1 examined where service requests were concentrated across San Francisco. Plotting more than two million individual requests would create substantial overplotting. We therefore aggregated requests into 150-meter grid cells using EPSG:26910 (UTM Zone 10N), which allows distances to be measured in meters.

**Figure 1. Where the requests were filed, by request type and tract income**

<iframe
  src="charts/fig1_requests_income_map.html"
  height="750"
  loading="lazy"
  title="Figure 1 — Geographic distribution of 311 requests">
</iframe>

[Open interactive map in a separate page](charts/fig1_requests_income_map.html)

The map includes 2,078,162 requests. Individual encampment outreach visits were excluded from the grid to protect privacy. Darker grid cells represent higher concentrations of service requests.

The map shows a concentration of service requests in the northeastern and eastern portions of San Francisco, particularly around Downtown area, the Tenderloin, South of Market, and the Mission District. Higher concentrations of requests may reflect population density, commercial activity, pedestrian traffic, or differences in reporting behavior.

We set the default to show all request concentrations. In the top right of the map, you may navigate around different service types to see their independent concentrations.


### 4.2 Distribution of Service Request Types

We examined the composition of service requests to determine whether certain categories disproportionately influenced our overall results. A ranked horizontal bar chart was selected because it allows direct comparisons between service frequencies while accommodating long category names.

**Figure 2. Share of requests by request type**

![Figure 2 — Distribution of 311 service requests](charts/fig3_requests_by_type.png)

Street and Sidewalk Cleaning accounted for 1,147,283 requests (54.4%), followed by Parking Enforcement with 386,456 requests (18.3%). Together, these two categories represented approximately 73% of all cleaned requests.

The composition of requests also differed between income groups. Street and Sidewalk Cleaning represented approximately 61.6% of requests in Q1 compared with 43.2% in Q4.

Combining all service categories could therefore make lower-income tracts appear to experience shorter closure times simply because they contain a larger proportion of faster services. This finding supports our decision to compare requests within the same service type and closure kind.

Given that Street and Sidewalk Cleaning accounted for more than half of all cleaned requests, we use it as our primary example in the following sections to illustrate temporal and spatial differences in closure times across income groups. The interactive visualizations also allow readers to explore other service categories.

### 4.3 Changes in Median Closure Time Over Time

We used an interactive line chart to study whether differences in closure times between income groups remained consistent throughout the study period. In the top right, there is a dropdown menu that allows users to compare each service category separately.

**Figure 3. Median time to close by year and request type**

<div class="chart-scroll">
  <div id="fig2" style="min-width:900px;height:580px;">
    Loading interactive chart...
  </div>
</div>

For Street and Sidewalk Cleaning (as an example), median closure times declined across all four income groups between 2022 and 2025.

**Table 6: Annual Median Closure Times for Street and Sidewalk Cleaning by Income Quartile**

| Year | Q1 | Q2 | Q3 | Q4 |
|---|---:|---:|---:|---:|
| 2022 | 20.9 hrs | 21.3 hrs | 21.1 hrs | 21.9 hrs |
| 2023 | 18.6 hrs | 15.9 hrs | 15.9 hrs | 17.0 hrs |
| 2024 | 5.2 hrs | 4.3 hrs | 3.3 hrs | 3.9 hrs |
| 2025 | 6.7 hrs | 4.6 hrs | 4.6 hrs | 5.5 hrs |

In 2022, requests in Q1 were closed approximately one hour faster than those in Q4. By 2025, this relationship had reversed, with Q1 experiencing a median closure time approximately 1.2 hours longer than Q4.

The most noticeable change occurred between 2023 and 2024, when closure times declined substantially across all four income groups. The simultaneous decline suggests that citywide operational or administrative changes may have influenced closure times. Further investigation into service procedures and recordkeeping would be necessary to explain this pattern.

### 4.4 Spatial Variation in Median Closure Times

We used a proportional symbol map to examine whether differences in closure times followed a consistent geographic pattern across census tracts. Census tract colors indicate income quartiles, while bubble sizes represent each tract's median closure time.

**Figure 4. Median time to close in each tract**

<iframe
  src="charts/fig4_median_time_bubble_map.html"
  height="800"
  loading="lazy"
  title="Figure 4 — Median closure time by census tract">
</iframe>

<p style="font-size: 0.85em; color: #777; font-style: italic; line-height: 1.5;">
Note: Closure times are displayed in hours for durations below 48 hours and in days for durations of 48 hours or more. All median closure times were calculated in days before conversion for display.
</p>

[Open interactive map in a separate page](charts/fig4_median_time_bubble_map.html)

For Street and Sidewalk Cleaning (as an example), the median closure times across the four income groups were as follows.

**Table 7. Overall Median Closure Times for Street and Sidewalk Cleaning by Income Quartile, 2022–2025**

| Income Group | Median Closure Time |
|---|---:|
| Q1 — Lowest | 13.0 hours |
| Q2 | 11.8 hours |
| Q3 | 10.7 hours |
| Q4 — Highest | 11.8 hours |

Although Q1 experienced the longest median closure time, closure times did not consistently decrease as income increased. Q3 recorded the shortest median closure time.

We also observed considerable variation within individual income groups. For street cleaning, tract-level median closure times ranged from approximately 3.6 to 23.1 hours in Q1 and 4.5 to 21.3 hours in Q4.

The considerable overlap between these ranges suggests that census tract income alone cannot explain geographic differences in closure times. Other factors, such as service demand, accessibility, staffing, and the location of maintenance facilities, may contribute to these differences.

### 4.5 Comparing the Lowest- and Highest-Income Census Tracts

To directly address our research question, we compared median closure times between Q1 and Q4 across all 20 service and closure groups. We used a diverging horizontal bar chart to display both the direction and magnitude of closure time differences.

**Figure 5. Q1 vs. Q4 differences in median time to close**

<div class="chart-scroll">
  <div id="fig5" style="min-width:950px;height:760px;">
    Loading interactive chart...
  </div>
</div>

We used 10% as a descriptive threshold to distinguish smaller differences from larger ones. This threshold does not establish statistical significance. Across the 20 comparison groups, we observed the following results.

<div class="stats">
  <div class="stat" style="border-top-color:#e08a3c;">
    <strong style="color:#b4621f;">4 Groups where Q1 waits at least 10% longer</strong>
  </div>
  <div class="stat" style="border-top-color:#1f4e79;">
    <strong style="color:#1f4e79;">7 Groups where Q4 waits at least 10% longer</strong>
  </div>
  <div class="stat" style="border-top-color:#888888;">
    <strong style="color:#666666;">9</strong>
    Groups within 10% of each other
  </div>
</div>

Tree Maintenance showed the largest relative difference, with a median closure time of 25.1 days in Q1 compared with 12.0 days in Q4. However, approximately 40.5% of tree maintenance requests in Q1 and 42.4% in Q4 remained open at the time of download. Consequently, these medians may underestimate the eventual time required to close requests.

The opposite pattern appeared in graffiti cases involving owner notification. These requests recorded a median closure time of 7.1 days in Q1 compared with 14.1 days in Q4.

Our initial hypothesis was supported for some service categories but was inconsistent across the full range of municipal services.

## 5. Limitations

### 5.1 Closure Time and Actual Service Completion
A request marked as closed in the 311 system does not necessarily indicate that the reported problem has been resolved. For example, a graffiti request may be closed when a property owner is notified, even though the graffiti has yet to be removed. We addressed this issue by distinguishing between closure kinds. However, the dataset does not consistently provide information on when the underlying problem was physically resolved.

### 5.2 Missing Data and Unresolved Requests
Our median closure time calculations only include closed requests because open requests have no recorded completion time. Requests that remain open may involve more complicated or time-consuming issues. Excluding these cases could underestimate actual waiting times, particularly for service categories with a high percentage of unresolved requests. To address this limitation, we reported the percentage of requests still open and flagged comparison groups where at least 20% of requests remained open in either Q1 or Q4.

### 5.3 Income Classification and Temporal Differences
Our 311 service request data covers 2022–2025, while the ACS 5-year income estimates cover 2020–2024. Because annual ACS estimates are unavailable at the census tract level, we applied a consistent income classification throughout the study period. This assumes that the relative income ranking of census tracts remained reasonably stable. Neighborhoods experiencing rapid socioeconomic changes may therefore be misclassified, potentially affecting our comparisons across income groups.

In addition, median household income represents the socioeconomic characteristics of a census tract. The dataset does not provide the individual income of residents submitting service requests. Our findings therefore describe differences between geographic areas and cannot establish whether individual residents receive different levels of service based on their personal income.

## 6. Conclusion
Our initial hypothesis was that lower-income census tracts would experience longer closure times than higher-income census tracts. Through above sections, Lower-income census tracts do not consistently experience longer 311 closure times across San Francisco. Across the 20 service and closure groups, four experienced closure times at least 10% longer in lower-income tracts, while seven experienced closure times at least 10% longer in higher-income tracts. The remaining nine groups recorded differences below 10%. We also found that the longest median closure times occurred across all four income quartiles, depending on the service category. These findings suggest that evaluating municipal service equity requires examining individual services, geographic conditions, and changes over time. A single citywide closure time measure can conceal important differences in service delivery. We recommend that San Francisco city departments investigate service-specific disparities, particularly in tree maintenance, street defects, and street cleaning. Departments could also track unresolved requests against median closure times to identify potential backlogs. Future work could include staffing levels, geographic proximity to service facilities, request urgency, and neighborhood-level characteristics. Survival analysis and comparison of census tracts in similar geographic areas could further clarify the relationship between income, location and service closure times.


## 7. Reference

City and County of San Francisco. 311 Cases. DataSF.
https://data.sfgov.org/City-Infrastructure/311-Cases/vw6y-z8j6

U.S. Census Bureau. American Community Survey, 2020–2024 Five-Year Estimates. Tables B19013 (Median Household Income) and B01003 (Total Population). Accessed through IPUMS NHGIS.
https://www.nhgis.org/

IPUMS NHGIS. 2024 Census Tract Geographic Boundaries.
https://www.nhgis.org/

CP101 Course Lectures and Labs

## 8. Reproducibility

Our [GitHub repository](https://github.com/KevinG89/SF-311-responsetime) contains the source code, analytical outputs, and instructions for reproducing our analysis.

The repository is organized into the following folders:

- `data/` — Raw, processed, and reference datasets.
- `src/data/` — Data downloading, cleaning, and spatial join functions.
- `src/analysis/` — Income classification and statistical calculations.
- `src/visualization/` — Static and interactive visualization functions.
- `notebooks/` — Exploratory data analysis and visualization notebooks.
- `outputs/` — Generated analytical tables.
- `logs/` — Data cleaning and validation records.
- `visualizations/` — Generated maps and charts.
- `docs/` — GitHub Pages website files.

Users can install the required Python packages by running `pip install -r requirements.txt` from the repository root.

The original 311 service request data is available through DataSF, while census tract income, population, and geographic boundaries are available through IPUMS NHGIS. Downloading NHGIS data requires a free account and API key.

The complete pipeline can be executed using `python -m src.main`. If raw datasets are already available, users can run `python -m src.main --start clean` to begin with data cleaning. Detailed setup instructions are provided in the repository's README.




<br>
---


<script src="https://cdn.plot.ly/plotly-4.1.1.min.js"></script>

<script>
async function loadFigure2() {
  const el = document.getElementById("fig2");

  try {
    const response = await fetch("charts/fig2.json");

    if (!response.ok) throw new Error("Missing figure data");

    const fig = await response.json();

    el.innerHTML = "";

    await Plotly.newPlot(
      el,
      fig.data,
      Object.assign({}, fig.layout, {
        height: 560,
        autosize: true,
        width: undefined
      }),
      {
        responsive: true,
        displaylogo: false
      }
    );

  } catch (error) {
    el.innerHTML =
      '<a href="charts/#year">Open Figure 2 here</a>';
  }
}

async function loadFigure5() {
  const el = document.getElementById("fig5");

  try {
    const response = await fetch("charts/index.html");

    if (!response.ok) throw new Error("Missing chart page");

    const html = await response.text();

    const match = html.match(
      /const\s+GAP\s*=\s*(\[[\s\S]*?\])\s*;/
    );

    if (!match) throw new Error("Chart data unavailable");

    const rows = JSON.parse(match[1]);

    const data = rows.map(r => ({
      ...r,
      gap: r.q1 >= r.q4
        ? (r.q1 / r.q4 - 1) * 100
        : -(r.q4 / r.q1 - 1) * 100,
      open: Math.max(r.o1, r.o4) >= 20
    })).sort((a,b) => a.gap - b.gap);

    const labels = data.map(r =>
      r.type + " — " + r.kind + (r.open ? " *" : "")
    );

    const colors = data.map(r =>
      Math.abs(r.gap) < 10
        ? "#a7a7ad"
        : r.gap > 0
          ? "#e08a3c"
          : "#1f4e79"
    );

    function formatTime(d) {
      if (d < 2/24) return (d * 1440).toFixed(0) + " min";
      if (d < 2) return (d * 24).toFixed(1) + " hours";
      return d.toFixed(1) + " days";
    }

    const bars = {
      type: "bar",
      orientation: "h",
      x: data.map(r => r.gap),
      y: labels,

      marker: {
        color: colors,
        opacity: data.map(r => r.open ? 0.55 : 1)
      },

      text: data.map(r =>
        Math.abs(r.gap).toFixed(1) + "%"
      ),

      textposition: "outside",
      cliponaxis: false,

      hovertemplate: data.map(r =>
        "<b>" + r.type + "</b><br>" +
        r.kind + "<br>" +
        "Q1 median: " + formatTime(r.q1) + "<br>" +
        "Q4 median: " + formatTime(r.q4) + "<br>" +
        "Q1 still open: " + r.o1 + "%<br>" +
        "Q4 still open: " + r.o4 + "%<br>" +
        "Q1 closed: " + r.n1.toLocaleString() + "<br>" +
        "Q4 closed: " + r.n4.toLocaleString() +
        "<extra></extra>"
      )
    };

    const layout = {
      height: 750,

      margin: {
        l: 320,
        r: 50,
        t: 70,
        b: 90
      },

      font: {
        family: "Arial",
        size: 13
      },

      paper_bgcolor: "#ffffff",
      plot_bgcolor: "#ffffff",
      showlegend: false,

      xaxis: {
        range: [-140,140],
        tickvals: [-100,-50,0,50,100],
        ticktext: ["100%","50%","0%","50%","100%"],
        title: {
          text: "Difference relative to the shorter median (%)"
        },
        gridcolor: "#eaeaea",
        zeroline: true,
        zerolinecolor: "#444444",
        fixedrange: true
      },

      yaxis: {
        fixedrange: true,
        automargin: true
      },

      shapes: [{
        type: "rect",
        xref: "x",
        yref: "paper",
        x0: -10,
        x1: 10,
        y0: 0,
        y1: 1,
        fillcolor: "#eeeeee",
        line: {width: 0},
        layer: "below"
      }],

      annotations: [
        {
          x: 0.2,
          y: 1.07,
          xref: "paper",
          yref: "paper",
          text: "<b>← Q4 waits longer</b>",
          font: {
            color: "#1f4e79",
            size: 15
          },
          showarrow: false
        },
        {
          x: 0.8,
          y: 1.07,
          xref: "paper",
          yref: "paper",
          text: "<b>Q1 waits longer →</b>",
          font: {
            color: "#b4621f",
            size: 15
          },
          showarrow: false
        },
        {
          x: 0.5,
          y: -0.13,
          xref: "paper",
          yref: "paper",
          text: "* At least 20% of requests still open in Q1 or Q4",
          font: {
            size: 12,
            color: "#666666"
          },
          showarrow: false
        }
      ]
    };

    el.innerHTML = "";

    await Plotly.newPlot(el, [bars], layout, {
      responsive: true,
      displaylogo: false
    });

  } catch (error) {
    el.innerHTML =
      '<a href="charts/#gap">Open Figure 5 here</a>';
  }
}

loadFigure2();
loadFigure5();
</script>
