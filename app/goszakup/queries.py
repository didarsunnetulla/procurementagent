"""GraphQL queries for ows.goszakup.gov.kz/v3/graphql.

Check field names against the live schema (https://ows.goszakup.gov.kz/help)
before production use — the operator occasionally extends or renames fields.
"""

SEARCH_TENDERS = """
query SearchTenders($filter: TrdBuyFiltersInput, $limit: Int) {
  TrdBuy(filter: $filter, limit: $limit) {
    id
    numberAnno
    nameRu
    totalSum
    countLots
    publishDate
    endDate
    orgBin
    orgNameRu
    customerBin
    customerNameRu
    RefTradeMethods { nameRu }
    RefBuyStatus { nameRu }
  }
}
"""

SEARCH_CONTRACTS = """
query SearchContracts($filter: ContractFiltersInput, $limit: Int) {
  Contract(filter: $filter, limit: $limit) {
    id
    contractNumber
    contractNumberSys
    trdBuyId
    customerBin
    supplierBiin
    contractSum
    contractSumWnds
    signDate
    crdate
    descriptionRu
    RefContractStatus { nameRu }
  }
}
"""
