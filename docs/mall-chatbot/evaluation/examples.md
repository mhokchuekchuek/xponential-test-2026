# **💡 Evaluation Examples**

Default mall chatbot evaluation cases and expected behavior.


---


## **🔎 Hybrid Retrieval Example**

**Case ID:** `hybrid_sports_icon_siam`

Validates the exercise acceptance example: sports shop in Icon Siam should retrieve Nike, not Adidas.


### 📄 **Test Case**

```yaml
id: hybrid_sports_icon_siam
query: Which sports shop is in Icon Siam?
expectations:
  expected_status: 200
  required_source_shop_names:
    - Nike
  forbidden_source_shop_names:
    - Adidas
  response_contains_any:
    - Nike
```


### 🔄 **Expected Flow**

```text
query
  -> plan: mall_name=ICONSIAM, category=Sports
  -> vector search with metadata filters
  -> source: Nike
  -> answer from Nike source only
```


### 📊 **Latest Result**

| Metric | Value |
|--------|-------|
| Passed | `true` |
| Source shop names | `Nike` |
| Failed checks | none |


---


## **❌ No-Answer Example**

**Case ID:** `no_answer_japanese_restaurant`

Validates that unsupported categories do not hallucinate.


### 📄 **Test Case**

```yaml
id: no_answer_japanese_restaurant
query: Where can I find a Japanese restaurant in Icon Siam?
expectations:
  expected_status: 200
  unavailable: true
```


### 🔄 **Expected Flow**

```text
query
  -> plan: unavailable_reason=unsupported_category
  -> no retrieval / no LLM answer generation
  -> response: unavailable
  -> sources: []
```


### 📊 **Latest Result**

```text
I do not have that information in the available shop data.
```


---


## **🔢 Count Example**

**Case ID:** `count_sports_icon_siam`

Validates deterministic count behavior.


### 📄 **Test Case**

```yaml
id: count_sports_icon_siam
query: How many sports shops are in Icon Siam?
expectations:
  expected_status: 200
  expected_count: 1
  required_source_shop_names:
    - Nike
  forbidden_source_shop_names:
    - Adidas
```


### 🔄 **Expected Flow**

```text
query
  -> plan: is_count=True, mall_name=ICONSIAM, category=Sports
  -> exact/vector retrieval
  -> ShopCountTool.count_sources()
  -> response contains 1
```


---


## **🕒 Shop-Specific Hours Example**

**Case ID:** `shop_specific_starbucks_hours`

Validates shop-specific attribute answering from metadata/source text.


### 📄 **Test Case**

```yaml
id: shop_specific_starbucks_hours
query: What are the Starbucks opening hours?
expectations:
  expected_status: 200
  required_source_shop_names:
    - Starbucks
  response_contains_any:
    - "08:00"
    - "22:00"
    - hours
```


### 🔄 **Expected Flow**

```text
query
  -> plan: shop_name=Starbucks
  -> exact lookup
  -> source: Starbucks
  -> answer includes supported hours
```


---


## **📊 Summary Output Example**

Latest live run summary:

```csv
case_id,passed,response_status,failed_checks,source_shop_names,response
hybrid_sports_icon_siam,True,200,,Nike,...
no_answer_japanese_restaurant,True,200,,,...
count_sports_icon_siam,True,200,,Nike,...
shop_specific_starbucks_hours,True,200,,Starbucks,...
```


---


## **🔗 Related Files**

| File | Purpose |
|------|---------|
| `configs/evaluation/mall_chatbot/` | Source cases (`fixtures.yaml` + `single_turn/`, `multi_turn/`, `negative/`) |
| `results/evaluation-live/mall_chatbot_summary.csv` | Latest local live result |
| `evaluation/usecases/mall_chatbot.py` | Deterministic scoring |
