let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_mfg_constant_explanation.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"N", Int64.Type}, {"ConstantPrediction", type number}, {"ActualMean", type number}, {"Metrics", type text}, {"FeatureDependent", type logical}, {"AllFeatureContributionsDays", type number}, {"Explanation", type text}}, "en-US")
in
    Typed
