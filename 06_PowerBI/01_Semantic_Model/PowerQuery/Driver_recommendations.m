let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_driver_recommendations.csv"), [Delimiter=",", Columns=11, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"PairID", type text}, {"FirstDepartment", type text}, {"FirstMeasure", type text}, {"SecondDepartment", type text}, {"SecondMeasure", type text}, {"N", Int64.Type}, {"Pearson", type number}, {"Spearman", type number}, {"Causal", type logical}, {"Recommendation", type text}, {"Certified", type logical}}, "en-US")
in
    Typed
