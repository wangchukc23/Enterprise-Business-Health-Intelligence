let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_reference_sensitivity.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"Feature", type text}, {"N", Int64.Type}, {"MeanReferenceImportance", type number}, {"MedianReferenceImportance", type number}, {"MeanAbsoluteAttributionDifference", type number}, {"SignAgreement", type number}, {"RankMean", Int64.Type}, {"RankMedian", Int64.Type}}, "en-US")
in
    Typed
