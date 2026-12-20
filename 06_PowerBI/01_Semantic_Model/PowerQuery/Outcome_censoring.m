let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_outcome_censoring.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Period", type text}, {"SourceRows", Int64.Type}, {"Eligible", Int64.Type}, {"UnavailableOutcome", Int64.Type}, {"AvailabilityRate", type number}}, "en-US")
in
    Typed
