let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_procurement_break_even.csv"), [Delimiter=",", Columns=11, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"Comparison", type text}, {"ReviewPerAlertWeight", type number}, {"DeltaFP", Int64.Type}, {"DeltaFN", Int64.Type}, {"DeltaAlerts", Int64.Type}, {"CrossoverMissWeight", type number}, {"Rule", type text}, {"NonnegativeDomain", type logical}, {"Hypothetical", type logical}, {"OperationalApproval", type logical}}, "en-US")
in
    Typed
