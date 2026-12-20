let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_feature_correlations.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Pair", type text}, {"N", Int64.Type}, {"Pearson", type number}, {"Spearman", type number}, {"Causal", type logical}, {"Feature_AsOf_Verified", type logical}}, "en-US")
in
    Typed
