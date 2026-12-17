# Evaluation results: `llm`

Provider: openai openai/gpt-oss-120b

Cases: 23 · **Pass rate: 100.0%** · tool 100.0% · args 100.0% · answer 100.0% · faithfulness 100.0%

By type: {'search': 100.0, 'analytics': 100.0, 'compare': 100.0, 'risk': 100.0}  
By language: {'ru': 100.0, 'en': 100.0, 'kk': 100.0}

| id | lang | question | tool | args | answer | faithful | note |
|---|---|---|---|---|---|---|---|
| s01 | ru | Найди тендеры на ремонт в Алматы | ✅ | ✅ | ✅ | ✅ | correct ids 4, gold 4, wrong 0 |
| s02 | ru | Покажи тендеры на услуги охраны в Шымкенте | ✅ | ✅ | ✅ | ✅ | correct ids 1, gold 1, wrong 0 |
| s03 | ru | Какие были закупки офисной мебели? | ✅ | ✅ | ✅ | ✅ | correct ids 7, gold 7, wrong 0 |
| s04 | ru | Тендеры на компьютерное оборудование | ✅ | ✅ | ✅ | ✅ | correct ids 5, gold 9, wrong 0 |
| s05 | ru | Тендеры в категории работы дороже 500 млн тенге | ✅ | ✅ | ✅ | ✅ | correct ids 10, gold 23, wrong 0 |
| s06 | ru | Договоры больше 300 млн | ✅ | ✅ | ✅ | ✅ | correct ids 10, gold 14, wrong 0 |
| s07 | ru | Какие договоры заключены с поставщиком с БИН 100540000105? | ✅ | ✅ | ✅ | ✅ | correct ids 4, gold 4, wrong 0 |
| s08 | ru | Тендеры заказчика с БИН 990140000001 на сумму от 50 млн | ✅ | ✅ | ✅ | ✅ | correct ids 7, gold 7, wrong 0 |
| s09 | ru | Договоры на организацию питания | ✅ | ✅ | ✅ | ✅ | correct ids 4, gold 5, wrong 0 |
| s10 | ru | Какие тендеры объявлены в Астане? | ✅ | ✅ | ✅ | ✅ | correct ids 6, gold 6, wrong 0 |
| s11 | en | Find office furniture tenders in Shymkent | ✅ | ✅ | ✅ | ✅ | correct ids 3, gold 3, wrong 0 |
| s12 | kk | Алматыдағы жөндеу тендерлерін көрсет | ✅ | ✅ | ✅ | ✅ | correct ids 4, gold 4, wrong 0 |
| a01 | ru | Сделай аналитику по услугам: кто топ поставщики? | ✅ | ✅ | ✅ | ✅ | top_supplier=ok, contracts_count=ok |
| a02 | ru | Какая экономия бюджета по закупкам работ? | ✅ | ✅ | ✅ | ✅ | savings_pct=ok |
| a03 | ru | Статистика закупок по Атырауской области: сколько тендеров? | ✅ | ✅ | ✅ | ✅ | tenders_count=ok |
| a04 | en | Show procurement analytics for goods: total number of tenders and savings | ✅ | ✅ | ✅ | ✅ | tenders_count=ok, savings_pct=ok |
| a05 | kk | Қызметтер санаты бойынша талдау жаса: ең ірі жеткізуші кім? | ✅ | ✅ | ✅ | ✅ | top_supplier=ok |
| c01 | ru | Сравни договоры DEMO-C-00002 и DEMO-C-00006 | ✅ | ✅ | ✅ | ✅ | mentioned 2/2 |
| c02 | en | Compare contracts DEMO-C-00010 and DEMO-C-00011. Which one is cheaper? | ✅ | ✅ | ✅ | ✅ | mentioned 2/2 |
| c03 | ru | Сравни договоры DEMO-C-00004, DEMO-C-00010 и DEMO-C-00012 по экономии | ✅ | ✅ | ✅ | ✅ | mentioned 3/3 |
| r01 | ru | Какие договоры на работы были расторгнуты? | ✅ | ✅ | ✅ | ✅ | correct ids 4, gold 4, wrong 0 |
| r02 | en | Which services contracts were awarded to a single source without competition? | ✅ | ✅ | ✅ | ✅ | correct ids 2, gold 2, wrong 0 |
| r03 | kk | Тауарлар бойынша бұзылған (расторгнут) шарттарды көрсет | ✅ | ✅ | ✅ | ✅ | correct ids 3, gold 3, wrong 0 |
