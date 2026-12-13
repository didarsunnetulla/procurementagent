# Evaluation results: `llm`

Provider: fallback claude-sonnet-5-5

Cases: 20 · **Pass rate: 0.0%** · tool 0.0% · args 0.0% · answer 0.0% · faithfulness 100.0%

By type: {'search': 0.0, 'analytics': 0.0, 'compare': 0.0}  
By language: {'ru': 0.0, 'en': 0.0, 'kk': 0.0}

| id | lang | question | tool | args | answer | faithful | note |
|---|---|---|---|---|---|---|---|
| s01 | ru | Найди тендеры на ремонт в Алматы | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 4, wrong 0 |
| s02 | ru | Покажи тендеры на услуги охраны в Шымкенте | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 3, wrong 0 |
| s03 | ru | Какие были закупки офисной мебели? | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 7, wrong 0 |
| s04 | ru | Тендеры на компьютерное оборудование | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 9, wrong 0 |
| s05 | ru | Тендеры в категории работы дороже 500 млн тенге | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 23, wrong 0 |
| s06 | ru | Договоры больше 300 млн | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 14, wrong 0 |
| s07 | ru | Какие договоры заключены с поставщиком с БИН 100540000105? | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 4, wrong 0 |
| s08 | ru | Тендеры заказчика с БИН 990140000001 на сумму от 50 млн | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 7, wrong 0 |
| s09 | ru | Договоры на организацию питания | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 5, wrong 0 |
| s10 | ru | Какие тендеры объявлены в Астане? | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 6, wrong 0 |
| s11 | en | Find office furniture tenders in Shymkent | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 3, wrong 0 |
| s12 | kk | Алматыдағы жөндеу тендерлерін көрсет | ❌ | ❌ | ❌ | ✅ | correct ids 0, gold 4, wrong 0 |
| a01 | ru | Сделай аналитику по услугам: кто топ поставщики? | ❌ | ❌ | ❌ | ✅ | top_supplier=miss, contracts_count=miss |
| a02 | ru | Какая экономия бюджета по закупкам работ? | ❌ | ❌ | ❌ | ✅ | savings_pct=miss |
| a03 | ru | Статистика закупок по Атырауской области: сколько тендеров? | ❌ | ❌ | ❌ | ✅ | tenders_count=miss |
| a04 | en | Show procurement analytics for goods: total number of tenders and savings | ❌ | ❌ | ❌ | ✅ | tenders_count=miss, savings_pct=miss |
| a05 | kk | Қызметтер санаты бойынша талдау жаса: ең ірі жеткізуші кім? | ❌ | ❌ | ❌ | ✅ | top_supplier=miss |
| c01 | ru | Сравни договоры DEMO-C-00002 и DEMO-C-00006 | ❌ | ❌ | ❌ | ✅ | mentioned 0/2 |
| c02 | en | Compare contracts DEMO-C-00010 and DEMO-C-00011. Which one is cheaper? | ❌ | ❌ | ❌ | ✅ | mentioned 0/2 |
| c03 | ru | Сравни договоры DEMO-C-00004, DEMO-C-00010 и DEMO-C-00012 по экономии | ❌ | ❌ | ❌ | ✅ | mentioned 0/3 |
