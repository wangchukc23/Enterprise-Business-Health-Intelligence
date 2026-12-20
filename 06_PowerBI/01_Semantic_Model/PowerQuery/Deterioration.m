let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_deterioration.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"Direction", type text}, {"Recent3VsPrior3", type number}, {"Flag", type logical}, {"ThresholdApproved", type logical}}, "en-US")
in
    Typed
