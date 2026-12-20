let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_quarterly.csv"), [Delimiter=",", Columns=11, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Period", type text}, {"Index", Int64.Type}, {"Measure", type text}, {"Value", type number}, {"N", Int64.Type}, {"SourceRows", Int64.Type}, {"Complete", type logical}, {"Eligible", type logical}, {"PeriodEnd", type date}, {"Department", type text}, {"Unit", type text}}, "en-US")
in
    Typed
