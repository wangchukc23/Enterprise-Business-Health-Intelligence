let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_temporal_findings.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"CompleteMonths", Int64.Type}, {"SlopePerMonth", type number}, {"Recent3VsPrior3", type number}, {"Interpretation", type text}, {"Certified", type logical}}, "en-US")
in
    Typed
