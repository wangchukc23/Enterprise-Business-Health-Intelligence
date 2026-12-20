let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_global_attributions.csv"), [Delimiter=",", Columns=15, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Partition", type text}, {"Reference", type text}, {"Feature", type text}, {"N", Int64.Type}, {"MeanLogit", type number}, {"MeanAbsLogit", type number}, {"MeanProbabilityContribution", type number}, {"MeanAbsProbabilityContribution", type number}, {"P05ProbabilityContribution", type number}, {"P50ProbabilityContribution", type number}, {"P95ProbabilityContribution", type number}, {"PositiveContributionRate", type number}, {"NegativeContributionRate", type number}, {"DescriptiveRank", Int64.Type}}, "en-US")
in
    Typed
