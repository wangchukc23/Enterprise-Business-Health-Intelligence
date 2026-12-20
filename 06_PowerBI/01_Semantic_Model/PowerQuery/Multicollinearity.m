let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_multicollinearity.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"N", Int64.Type}, {"VIF", type number}, {"Status", type text}}, "en-US")
in
    Typed
