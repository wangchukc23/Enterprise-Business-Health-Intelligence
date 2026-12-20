let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_eda_findings.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"Evidence", type text}, {"Interpretation", type text}, {"Restriction", type text}, {"Certified", type logical}}, "en-US")
in
    Typed
